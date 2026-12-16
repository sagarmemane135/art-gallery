# 07. API and Interaction Design

## 1. General approach
Phase 1 is a server-rendered Django application using Django Templates, HTMX, and Alpine.js. Do not create a public REST API by default. Use normal Django views and HTMX endpoints for progressive interactions.

## 2. Interaction principles
- Use POST for state-changing operations.
- Keep CSRF protection enabled.
- Validate all input server-side.
- Return clear form errors and status messages.
- Use redirects after successful form submissions where appropriate.
- HTMX endpoints should return focused HTML fragments, not duplicate business logic.
- Business rules belong in service/domain functions shared by normal and HTMX views.

## 3. Implemented routes (M1–M9)
- `GET /` (`core:home`): Public creator-gallery homepage with active category links and featured published artworks.
- `GET /gallery/` (`catalog:gallery_list`): Public published catalogue with search (`?q=`), sorting (`?sort=newest|price_asc|price_desc`), pagination, and HTMX partial grid swap (`HX-Request: true`).
- `GET /gallery/category/<slug>/` (`catalog:category_detail`): Category-filtered published catalogue (404 for inactive/missing categories).
- `GET /gallery/artwork/<slug>/` (`catalog:product_detail`): Published artwork detail page with image gallery, frame/option price preview, sellable stock status, guest/authenticated wishlist toggle, authenticated order-prep form, and customisation request CTA.
- `GET /wishlist/` (`wishlist:detail`), `GET /wishlist/guest-items/` (`wishlist:guest_items`), `POST /wishlist/toggle/<product_id>/` (`wishlist:toggle`), `POST /wishlist/merge/` (`wishlist:merge`): Browser-local guest wishlist, authenticated DB wishlist (with HTMX toggle), and automatic guest-to-account merge (`D-031`).
- `GET /orders/prepare/` (`orders:prep_list`), `POST /orders/prepare/add/` (`orders:prep_add`), `POST /orders/prepare/<item_id>/update/` (`orders:prep_update`), `POST /orders/prepare/<item_id>/remove/` (`orders:prep_remove`): Strictly authenticated, owner-scoped order request preparation with server-side stock validation and delivery address submission form.
- `POST /orders/submit/` (`orders:order_submit`), `GET /orders/` (`orders:order_list`), `GET /orders/<order_reference>/` (`orders:order_detail`), `GET /orders/<order_reference>/invoice/` (`orders:order_invoice`), `POST /orders/<order_reference>/quotes/<quote_id>/approve/` (`orders:quote_approve`), `POST /orders/<order_reference>/quotes/<quote_id>/reject/` (`orders:quote_reject`): Owner-scoped order request submission, order history/detail with immutable snapshots, printable Order Receipt / Tax Invoice (post-payment-verification, owner/staff only), active quote breakdown & approve/reject, post-approval payment instructions, shipment tracking, and status timeline.
- `POST /payments/submit/<order_reference>/` (`payments:submit`), `GET /payments/submissions/<submission_id>/evidence/` (`payments:evidence`): Owner-scoped payment reference/evidence submission (only after quote approval; never marks paid) and owner/staff-only evidence viewing.
- `GET/POST /admin/orders/order/<order_id>/issue-quote/` (`admin:orders_order_issue_quote`), `GET/POST /admin/payments/paymentsubmission/<submission_id>/verify/` (`admin:payments_paymentsubmission_verify`), & `GET /admin/analytics/` (`analytics:dashboard`): Staff-only Unfold views to issue versioned final quotes, manually verify/reject payments (deducting reserved stock per `D-030`), and review operational analytics (no customer PII).
- `GET /orders/customisations/` (`orders:customisation_list`), `GET/POST /orders/customisations/new/<slug>/` (`orders:customisation_create`), `GET /orders/customisations/<request_id>/` (`orders:customisation_detail`), `POST /orders/customisations/<request_id>/reply/` (`orders:customisation_reply`), `GET /orders/customisations/<request_id>/attachment/` (`orders:customisation_attachment`), `GET /orders/customisations/<request_id>/messages/<message_id>/attachment/` (`orders:customisation_message_attachment`): Strictly authenticated, owner-scoped customisation requests and `needs_clarification` Q&A reply loop (`D-038`) with Pillow-validated optional reference images (`D-032`) and owner/staff-only attachment serving.
- `GET /health/` (`core:health`): Public JSON readiness check (`{"status": "ok"}`) verifying database connectivity.
- `/admin/`: Django Unfold administration interface (authentication required; anonymous requests redirect to `/admin/login/`).
- `GET/POST /accounts/register/` (`accounts:register`): Customer registration with disposable-email blocking, rate limiting, and signed verification email.
- `GET /accounts/verification-sent/` (`accounts:verification_sent`): Post-registration confirmation page.
- `GET /accounts/verify-email/<uidb64>/<token>/` (`accounts:verify_email`): Signed email verification endpoint (24h default expiry).
- `GET/POST /accounts/resend-verification/` (`accounts:resend_verification`): Rate-limited, non-enumerating verification resend.
- `GET/POST /accounts/login/` (`accounts:login`): Email/password sign-in (blocks unverified emails; rate-limited).
- `POST /accounts/logout/` (`accounts:logout`): CSRF-protected POST-only sign-out.
- `/accounts/password-reset/` flow (`accounts:password_reset`, `password_reset_done`, `password_reset_confirm`, `password_reset_complete`): Standard Django password reset views.
- `GET/POST /accounts/profile/` (`accounts:profile`): Authenticated customer profile update (`display_name`, optional `phone_number`, optional `whatsapp_number`).
- `GET /accounts/addresses/` (`accounts:address_list`), `GET/POST /accounts/addresses/new/` (`accounts:address_create`), `GET/POST /accounts/addresses/<id>/edit/` (`accounts:address_edit`), `POST /accounts/addresses/<id>/delete/` (`accounts:address_delete`), `POST /accounts/addresses/<id>/set-default/` (`accounts:address_set_default`): Strictly owner-scoped India delivery address CRUD.

## 4. Candidate interaction endpoints (upcoming milestones)
These are conceptual routes, not a mandate to implement all endpoints immediately:
- Catalogue list/detail
- Registration/login/logout
- Customer profile and address CRUD
- Wishlist add/remove
- Order request creation
- Customisation request submission
- Quote detail and customer approve/reject
- Payment reference submission
- Customer order history/detail
- Admin order review and quote creation
- Admin payment verification

## 4. Future integration boundaries
If an external payment gateway is approved later:
- Use provider-specific adapter/service.
- Verify webhook signatures.
- Make webhook processing idempotent.
- Never trust browser redirect parameters as final payment confirmation.
- Keep provider transaction identifiers and reconciliation state.

If WhatsApp automation is approved:
- Encapsulate provider-specific calls behind a notification adapter.
- Keep click-to-chat support separate from automated messaging.
- Handle provider failure without corrupting order state.

## 5. API documentation rule
Document only routes that exist or are approved for the current milestone. Update this document when endpoints, payloads, permissions, or response behaviour change.
