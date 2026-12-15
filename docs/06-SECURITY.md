# 06. Security Requirements

## 1. Authentication
- Use Django's established authentication mechanisms.
- Store passwords only using Django password hashing.
- Normalize email addresses and enforce uniqueness.
- Apply rate limits to login/registration/reset flows where appropriate.
- Disposable-email blocking is a risk-reduction measure, not a guarantee of identity.

## 2. Authorization
- Enforce permissions in views/services, not only in templates.
- Customers may access only their own profile, addresses, wishlist, and orders.
- Only authorized creator/admin users may manage products, prices, inventory, quotes, payment instructions, tax settings, and payment verification.
- Future seller-level permissions require a separate design and threat review.

## 3. Payment safety
- Do not store card data.
- Do not treat UPI intent, QR display, screenshots, or user claims as proof of payment.
- Manual verification must be performed by an authorized administrator.
- Record verifier, timestamp, payment reference, and outcome.
- Protect bank/UPI receiving details from unauthorized modification.
- Never place secret credentials in source control.

## 4. File uploads
- Allow only explicitly approved image formats.
- Validate file content, not only extension or browser-provided MIME type.
- Set maximum file size and image dimensions.
- Generate safe storage names.
- Prevent uploaded files from being executed.
- Consider image re-encoding and metadata stripping.
- Restrict customisation attachments separately if enabled.
- Store media outside executable application paths where possible.

## 5. Web application controls
- CSRF protection for state-changing requests.
- Secure, HttpOnly, appropriately SameSite cookies.
- HTTPS in production.
- Secure headers and Django production settings.
- Validate and encode user-provided content to prevent XSS.
- Use ORM parameterization; avoid unsafe raw SQL.
- Protect against IDOR by checking object ownership.
- Keep dependencies patched.

## 6. Privacy and retention
- Collect only information needed for orders and support.
- Protect addresses and payment evidence.
- Define retention/deletion policy before production launch.
- Avoid putting customer PII in logs, analytics, or error reports.
- Restrict admin access and use strong admin credentials/2FA where available.

## 7. Auditability
Record who changed:
- Product prices and variants
- Inventory quantities
- Order quote versions
- Payment verification status
- Payment receiving instructions
- Tax/invoice settings
- Order status

## 8. Production readiness checklist
- DEBUG disabled.
- Strong secret key and environment-based secrets.
- Allowed hosts and trusted origins configured.
- HTTPS and secure cookies enabled.
- Database backups tested.
- Media backup/retention plan documented.
- Admin access restricted.
- Error reporting configured without leaking secrets/PII.
- Dependency and migration review completed.
