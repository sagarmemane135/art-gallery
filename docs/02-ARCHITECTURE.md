# 02. Architecture

## 1. Architecture goals
- Deliver Phase 1 quickly without building a marketplace prematurely.
- Keep business rules server-side and testable.
- Use Django's strengths and avoid unnecessary frontend complexity.
- Support future seller ownership as an evolution, not a Phase 1 feature.
- Keep hosting portable while provider selection is open.

## 2. Proposed architecture
**Style:** Django modular monolith.

**Frontend:** Django Templates + HTMX + Alpine.js (approved direction).

**Admin:** Django Unfold.

**Backend:** Python + Django.

**Database:** SQLite (approved for initial phase per D-021; keep ORM usage portable for future PostgreSQL migration if needed).

**Media:** Local filesystem folder (`MEDIA_ROOT`, approved for initial phase per D-022; keep Django storage backend swappable for future object storage). Pillow is approved for image validation and processing (D-026).

**External integrations:** Email and WhatsApp support/notifications are optional integration boundaries. Phase 1 payments are external UPI/bank transfer with manual verification.

## 3. Logical components / proposed Django apps
Names are suggestions and may be adjusted during architecture review.

- `core`: shared utilities, health checks, common base models.
- `accounts`: registration, authentication, customer profile, addresses.
- `catalog`: categories, products, product options/variants, product images.
- `inventory`: stock records, stock movements, availability rules.
- `wishlist`: guest-local and authenticated wishlist behaviour.
- `orders`: order requests, order items, customisation requests, quote versions, status history.
- `payments`: payment instructions, submitted references/evidence, manual verification records.
- `shipping`: destination and seller-entered shipping quote details.
- `store_settings`: store identity, contact, WhatsApp, payment, invoice/tax configuration.
- `analytics`: operational summaries and reports.
- `notifications`: email/WhatsApp adapters and notification records.

Avoid creating an app for every model. Boundaries should reflect business capabilities.

## 4. High-level request flow
1. Browser requests a Django-rendered page.
2. Django view/controller validates request and permissions.
3. Domain/service layer applies business rules.
4. Django ORM persists changes.
5. Templates render HTML; HTMX updates targeted fragments; Alpine.js handles small client-side interactions.
6. Background task processing is not assumed in Phase 1. Add it only if a confirmed notification or processing requirement justifies it.

## 5. Order and payment boundaries
- Order request, quote, customer quote approval, payment submission, payment verification, and fulfilment are separate states/events.
- Quote creation must snapshot item prices/options and calculate a transparent total.
- The server calculates and validates totals. Never trust browser-submitted totals.
- Payment verification is a privileged manual action in Phase 1.
- Payment gateway integration later should implement a provider adapter and verified server-side callbacks/webhooks. Do not build a fake gateway abstraction before a real need exists.

## 6. Data ownership and future sellers
Phase 1 can operate with a single configured creator. If future seller collaboration is likely, consider an explicit seller/owner relation in the data model only after reviewing migration and access-control costs. Do not add seller tenancy, seller dashboards, commissions, or settlement logic without approval.

## 7. Security architecture
- Django authentication and permissions.
- Server-side object-level access checks for customer orders and addresses.
- Admin-only permissions for price, inventory, quote, payment, and settings changes.
- CSRF protection for state-changing requests.
- Secure upload validation and storage.
- Environment-based configuration and secret management.
- Audit records for sensitive state changes.

## 8. Deployment architecture
Hosting is undecided. Keep the application compatible with a conventional Python/Django deployment:
- WSGI/ASGI application server as required.
- Reverse proxy / managed ingress supplied by hosting platform.
- SQLite initially (with persistent volume and scheduled backups in production), or PostgreSQL if migrated later.
- Local folder media storage initially (must be on persistent storage, not ephemeral container disk, in production).
- TLS, backups, monitoring, and log retention configured before launch.

Do not choose or provision a cloud provider until the owner approves cost, operational complexity, region, and backup requirements.

## 9. Architecture decisions requiring approval
- Hosting provider and deployment model.
- Whether a background worker is necessary for notifications.
- Exact app boundaries and model ownership.
- Whether customer-uploaded customisation references are needed in Phase 1 and allowed file types/limits.
