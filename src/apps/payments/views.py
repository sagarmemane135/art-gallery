import mimetypes

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.accounts.services import ensure_profile
from apps.orders.models import Order

from .forms import PaymentSubmissionForm
from .models import PaymentSubmission
from .services import submit_payment_reference


@login_required
@require_POST
def payment_submit_view(request: HttpRequest, order_reference: str) -> HttpResponse:
    """Customer submits external payment reference/evidence (never marks paid)."""
    profile = ensure_profile(request.user)
    order = get_object_or_404(Order, order_reference=order_reference, customer=profile)
    form = PaymentSubmissionForm(request.POST, request.FILES)
    if not form.is_valid():
        first_err = next(iter(form.errors.values()))[0]
        messages.error(request, first_err)
        return redirect("orders:order_detail", order_reference=order.order_reference)

    try:
        submit_payment_reference(
            profile=profile,
            order=order,
            method=form.cleaned_data["method"],
            transaction_reference=form.cleaned_data["transaction_reference"],
            evidence_image=form.cleaned_data.get("evidence_image"),
        )
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.success(
            request,
            "Payment reference submitted. Payment remains pending until manually verified by the creator.",
        )
    return redirect("orders:order_detail", order_reference=order.order_reference)


@login_required
def payment_evidence_view(request: HttpRequest, submission_id: int) -> HttpResponse:
    """Serve customer payment evidence strictly to the order owner or staff creator."""
    qs = PaymentSubmission.objects.select_related("order__customer__user")
    if request.user.is_staff:
        submission = get_object_or_404(qs, pk=submission_id)
    else:
        profile = ensure_profile(request.user)
        submission = get_object_or_404(qs, pk=submission_id, order__customer=profile)

    if not submission.evidence_image:
        raise Http404("No payment evidence uploaded.")

    content_type, _ = mimetypes.guess_type(submission.evidence_image.name)
    return FileResponse(
        submission.evidence_image.open("rb"),
        content_type=content_type or "application/octet-stream",
    )
