from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin, StackedInline

from apps.catalog.media_utils import validate_and_sanitize_image

from .forms import ManualPaymentVerificationForm
from .models import (
    PaymentInstruction,
    PaymentInstructionAuditLog,
    PaymentSubmission,
    PaymentVerification,
)
from .services import verify_payment_submission


class PaymentInstructionAdminForm(forms.ModelForm):
    class Meta:
        model = PaymentInstruction
        fields = "__all__"
        widgets = {
            "qr_image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_qr_image(self):
        uploaded = self.cleaned_data.get("qr_image")
        if uploaded and hasattr(uploaded, "read") and "qr_image" in self.changed_data:
            return validate_and_sanitize_image(uploaded)
        return uploaded


@admin.register(PaymentInstruction)
class PaymentInstructionAdmin(ModelAdmin):
    form = PaymentInstructionAdminForm
    list_display = ("display_name", "method", "upi_id", "bank_name", "is_active", "updated_at")
    list_filter = ("method", "is_active")
    search_fields = ("display_name", "upi_id", "bank_name", "bank_account_name")
    readonly_fields = ("created_at", "updated_at")

    def save_model(self, request, obj: PaymentInstruction, form, change: bool) -> None:
        super().save_model(request, obj, form, change)
        changed = ", ".join(form.changed_data) if form.changed_data else "no fields"
        PaymentInstructionAuditLog.objects.create(
            instruction=obj,
            action="updated" if change else "created",
            summary=f"Changed: {changed}",
            changed_by=request.user,
        )


@admin.register(PaymentInstructionAuditLog)
class PaymentInstructionAuditLogAdmin(ModelAdmin):
    list_display = ("instruction", "action", "summary", "changed_by", "changed_at")
    list_filter = ("action", "changed_at")
    readonly_fields = ("instruction", "action", "summary", "changed_by", "changed_at")

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


class PaymentVerificationInline(StackedInline):
    model = PaymentVerification
    extra = 0
    can_delete = False
    readonly_fields = ("outcome", "verified_by", "verified_at", "internal_note")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None) -> bool:
        return False


@admin.register(PaymentSubmission)
class PaymentSubmissionAdmin(ModelAdmin):
    list_display = (
        "order",
        "method",
        "transaction_reference",
        "status",
        "verify_action_link",
        "submitted_at",
    )
    list_filter = ("status", "method", "submitted_at")
    search_fields = ("order__order_reference", "transaction_reference", "order__customer__user__email")
    readonly_fields = (
        "order",
        "quote",
        "method",
        "transaction_reference",
        "protected_evidence_link",
        "status",
        "verify_action_link",
        "submitted_at",
    )
    fields = readonly_fields
    inlines = [PaymentVerificationInline]

    def has_add_permission(self, request) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "<int:submission_id>/verify/",
                self.admin_site.admin_view(self.verify_payment_view),
                name="payments_paymentsubmission_verify",
            ),
        ]
        return custom + urls

    @admin.display(description="Evidence (protected)")
    def protected_evidence_link(self, obj: PaymentSubmission) -> str:
        if not obj.pk or not obj.evidence_image:
            return "None"
        url = reverse("payments:evidence", args=[obj.pk])
        return format_html('<a href="{}" target="_blank" rel="noopener">View evidence image</a>', url)

    @admin.display(description="Manual Verification")
    def verify_action_link(self, obj: PaymentSubmission) -> str:
        if not obj.pk:
            return "-"
        if obj.status != PaymentSubmission.Status.PENDING:
            return obj.get_status_display()
        url = reverse("admin:payments_paymentsubmission_verify", args=[obj.pk])
        return format_html('<a href="{}" style="font-weight:600;">Verify / Reject</a>', url)

    def verify_payment_view(self, request, submission_id: int):
        submission = get_object_or_404(
            PaymentSubmission.objects.select_related("order__customer__user", "quote"),
            pk=submission_id,
        )
        if not self.has_change_permission(request, submission):
            raise PermissionDenied

        if request.method == "POST":
            form = ManualPaymentVerificationForm(request.POST)
            if form.is_valid():
                try:
                    verify_payment_submission(
                        submission=submission,
                        outcome=form.cleaned_data["outcome"],
                        internal_note=form.cleaned_data.get("internal_note", ""),
                        verifier=request.user,
                    )
                except ValidationError as exc:
                    form.add_error(None, exc.messages[0])
                else:
                    self.message_user(
                        request,
                        f"Payment verification recorded for {submission.order.order_reference}.",
                        level=messages.SUCCESS,
                    )
                    return redirect("admin:payments_paymentsubmission_change", submission.pk)
        else:
            form = ManualPaymentVerificationForm()

        context = {
            **self.admin_site.each_context(request),
            "title": f"Verify Payment — {submission.order.order_reference}",
            "submission": submission,
            "form": form,
            "opts": self.model._meta,
        }
        return render(request, "admin/payments/verify_payment.html", context)
