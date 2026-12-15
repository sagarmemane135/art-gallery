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

## 3. Implemented routes (M1)
- `GET /` (`core:home`): Public landing placeholder using base mobile-first template (`Django Templates + HTMX + Alpine.js`).
- `GET /health/` (`core:health`): Public JSON readiness check (`{"status": "ok"}`) verifying database connectivity.
- `/admin/`: Django Unfold administration interface (authentication required; anonymous requests redirect to `/admin/login/`).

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
