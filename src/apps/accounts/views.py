from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    CustomerAddressForm,
    CustomerLoginForm,
    CustomerProfileForm,
    CustomerRegistrationForm,
    ResendVerificationForm,
)
from .models import CustomerAddress, User
from .services import (
    delete_customer_address,
    ensure_profile,
    get_client_ip,
    is_rate_limited,
    register_customer,
    save_customer_address,
    send_verification_email,
    set_default_address,
    verify_email_token,
)


def register_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        ip = get_client_ip(request)
        if is_rate_limited("register", ip, limit=10, window_seconds=900):
            messages.error(request, "Too many registration attempts. Please try again later.")
            return render(
                request,
                "accounts/register.html",
                {"form": CustomerRegistrationForm()},
                status=429,
            )

        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            register_customer(
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password1"],
                display_name=form.cleaned_data["display_name"],
                phone_number=form.cleaned_data["phone_number"],
                whatsapp_number=form.cleaned_data["whatsapp_number"],
                request=request,
            )
            messages.success(
                request,
                "Account created. Please check your email and click the verification link before signing in.",
            )
            return redirect("accounts:verification_sent")
    else:
        form = CustomerRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def verification_sent_view(request: HttpRequest) -> HttpResponse:
    return render(request, "accounts/verification_sent.html")


def verify_email_view(request: HttpRequest, uidb64: str, token: str) -> HttpResponse:
    user = verify_email_token(uidb64, token)
    if user is None:
        messages.error(
            request,
            "That verification link is invalid or has expired. You can request a new link below.",
        )
        return redirect("accounts:resend_verification")

    messages.success(request, "Your email address is verified. You can now sign in.")
    return redirect("accounts:login")


def resend_verification_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        ip = get_client_ip(request)
        if is_rate_limited("resend_verification", ip, limit=5, window_seconds=900):
            messages.error(request, "Too many requests. Please wait before trying again.")
            return render(
                request,
                "accounts/resend_verification.html",
                {"form": ResendVerificationForm()},
                status=429,
            )

        form = ResendVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            user = User.objects.filter(email=email, is_active=True, email_verified=False).first()
            if user is not None:
                send_verification_email(user, request)
            # Always show the same message to avoid account enumeration.
            messages.info(
                request,
                "If an unverified account exists for that email, a fresh verification link has been sent.",
            )
            return redirect("accounts:verification_sent")
    else:
        form = ResendVerificationForm()

    return render(request, "accounts/resend_verification.html", {"form": form})


def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    next_url = request.POST.get("next") or request.GET.get("next") or ""
    if request.method == "POST":
        ip = get_client_ip(request)
        if is_rate_limited("login", ip, limit=15, window_seconds=900):
            messages.error(request, "Too many sign-in attempts. Please try again later.")
            return render(
                request,
                "accounts/login.html",
                {"form": CustomerLoginForm(request=request), "next": next_url},
                status=429,
            )

        form = CustomerLoginForm(request=request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user is not None:
                login(request, user)
                if next_url and url_has_allowed_host_and_scheme(
                    url=next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)
                return redirect("accounts:profile")
    else:
        form = CustomerLoginForm(request=request)

    return render(request, "accounts/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("core:home")


@login_required
def profile_view(request: HttpRequest) -> HttpResponse:
    profile = ensure_profile(request.user)
    if request.method == "POST":
        form = CustomerProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    else:
        form = CustomerProfileForm(instance=profile)

    from apps.orders.models import CustomisationRequest, Order
    from apps.wishlist.models import WishlistItem

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "profile": profile,
            "account_stats": {
                "addresses": CustomerAddress.objects.filter(customer=profile).count(),
                "orders": Order.objects.filter(customer=profile).count(),
                "customisations": CustomisationRequest.objects.filter(customer=profile).count(),
                "wishlist": WishlistItem.objects.filter(customer=profile).count(),
            },
        },
    )


@login_required
def address_list_view(request: HttpRequest) -> HttpResponse:
    profile = ensure_profile(request.user)
    addresses = CustomerAddress.objects.filter(customer=profile)
    return render(request, "accounts/address_list.html", {"addresses": addresses})


@login_required
def address_create_view(request: HttpRequest) -> HttpResponse:
    profile = ensure_profile(request.user)
    if request.method == "POST":
        form = CustomerAddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            save_customer_address(profile=profile, address=address)
            messages.success(request, "Delivery address saved.")
            return redirect("accounts:address_list")
    else:
        form = CustomerAddressForm()

    return render(
        request,
        "accounts/address_form.html",
        {"form": form, "page_title": "Add delivery address"},
    )


@login_required
def address_edit_view(request: HttpRequest, address_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    address = get_object_or_404(CustomerAddress, pk=address_id, customer=profile)
    if request.method == "POST":
        form = CustomerAddressForm(request.POST, instance=address)
        if form.is_valid():
            updated = form.save(commit=False)
            save_customer_address(profile=profile, address=updated)
            messages.success(request, "Delivery address updated.")
            return redirect("accounts:address_list")
    else:
        form = CustomerAddressForm(instance=address)

    return render(
        request,
        "accounts/address_form.html",
        {"form": form, "address": address, "page_title": "Edit delivery address"},
    )


@login_required
@require_POST
def address_delete_view(request: HttpRequest, address_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    get_object_or_404(CustomerAddress, pk=address_id, customer=profile)
    delete_customer_address(profile=profile, address_id=address_id)
    messages.success(request, "Delivery address deleted.")
    return redirect("accounts:address_list")


@login_required
@require_POST
def address_set_default_view(request: HttpRequest, address_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    get_object_or_404(CustomerAddress, pk=address_id, customer=profile)
    set_default_address(profile=profile, address_id=address_id)
    messages.success(request, "Default delivery address updated.")
    return redirect("accounts:address_list")
