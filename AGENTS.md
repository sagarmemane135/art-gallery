# Art Gallery Project: Agent Instructions

## Mission
Build a mobile-friendly Django e-commerce website for a creator-led art gallery. The initial operating model is one creator/seller. The system must be designed so that selected multi-seller capabilities can be introduced later without turning Phase 1 into a marketplace.

## Mandatory reading order
Before planning or changing code, read:
1. `docs/00-PROJECT-OVERVIEW.md`
2. `docs/01-SRS.md`
3. `docs/11-DECISION-LOG.md`
4. The relevant architecture, workflow, security, UI, and testing documents.
5. The relevant `.agents/rules/` files.

If documents conflict, do not silently choose. Report the conflict and ask for a decision. The SRS describes business requirements; the decision log distinguishes approved decisions from recommendations and unresolved items.

## Non-negotiable working rules
- Do not implement multiple milestones in one task.
- Start each task with a concise plan: requirement IDs, files likely to change, risks, and tests.
- Wait for approval before making architectural changes or expanding scope.
- Implement only the approved milestone.
- Do not replace Django Templates + HTMX + Alpine.js with React, Next.js, Vue, or another frontend stack without explicit approval.
- Use Django Unfold for the admin interface. Do not build a separate custom admin unless explicitly approved.
- Keep the initial application a modular monolith. Do not introduce microservices or Kubernetes for the application without explicit approval.
- Do not add features just because they are common in e-commerce products.
- Do not invent business rules, tax rates, shipping rates, payment verification, or refund policies.
- When a requirement is ambiguous, document the ambiguity and ask one focused question rather than guessing.
- Update documentation, decision log, and requirements traceability when behaviour or scope changes.
- Never claim a feature is complete merely because a model, endpoint, or template exists. It must meet acceptance criteria and have appropriate tests.

## Business invariants
1. Phase 1 is operated by one creator/seller.
2. Customer registration is required before placing an order/purchase. A guest may keep a wishlist locally, but cannot complete a purchase without registering.
3. Customer accounts use email and password. Disposable/temporary email addresses are to be blocked. Do not use phone-only authentication unless approved.
4. Customers can save multiple delivery addresses.
5. Products need admin-configurable pricing/variants and quantity-based stock where applicable. Some artworks may have multiple copies; do not assume every artwork is unique.
6. Customer customisation requests must be supported. Do not promise that a request is accepted until the seller reviews it.
7. All orders use the seller-confirmation/final-quote approach because shipping may vary. The seller confirms the final payable amount, including shipping; the customer must approve it before payment is treated as due.
8. UPI QR/intent and bank transfer are the Phase 1 payment methods. A future payment gateway is out of Phase 1.
9. A QR display, UPI intent launch, customer statement, or uploaded screenshot is not proof that money has reached the seller. Payment must be manually verified/reconciled in Phase 1.
10. Shipping is customer-paid. Shipping cost is included in the seller-confirmed final amount. The shipping calculation approach must be configurable/manual initially; do not invent carrier integrations or rates.
11. Initial market is India. International shipping is future scope.
12. GST invoice behaviour must be configurable. Never invent a GST rate or imply that GST registration/collection is legally required or permitted. Only apply tax rules configured by the business after appropriate confirmation.
13. Cancellations, refunds, and returns are later-phase capabilities. Phase 1 should direct customers to WhatsApp support rather than pretending automated return/refund processing exists.
14. WhatsApp is the initial support/contact channel. Notifications through WhatsApp may be added where feasible and approved; do not assume an official API or paid provider is configured.
15. Video uploads are excluded from Phase 1.
16. The admin must be usable on mobile, including product and image management using a phone camera or file picker where supported by the browser/device.
17. No homepage/page builder is required. The homepage can be a designed template with content managed through approved admin settings.
18. Initially, only the creator submits and approves products/listings. Future seller permissions are not Phase 1.

## Technology direction
- Approved frontend direction: Django Templates + HTMX + Alpine.js.
- Admin direction: Django Unfold.
- Backend: Python + Django.
- Database: PostgreSQL is a proposed default, not a confirmed business decision unless explicitly approved in the decision log.
- Image processing: Pillow is a proposed implementation dependency.
- Hosting/deployment provider is undecided. Keep deployment portable and document provider-specific assumptions.
- Prefer a modular monolith with clear Django apps and service boundaries.

## Security and privacy
- Follow Django security guidance and OWASP principles.
- Never commit secrets, payment credentials, private keys, production data, or customer personal data.
- Use environment variables or a secret manager for secrets.
- Enforce authorization on the server. Hiding a button is not authorization.
- Validate uploads, file size, file type, and image dimensions. Do not trust client MIME types.
- Protect customer addresses, order details, and payment evidence.
- Use CSRF protection and secure session/cookie settings in production.
- Log administrative actions that affect prices, stock, order totals, payment status, and tax settings.
- Do not store full card data. Phase 1 does not use card payments.

## Definition of done for every milestone
- Requirement IDs mapped to the implementation.
- Acceptance criteria satisfied.
- Relevant unit/integration tests added and passing.
- Authorization and validation checked.
- Mobile/responsive behaviour checked for affected screens.
- Documentation and traceability updated.
- No unrelated refactoring or scope creep.
- A clear summary lists files changed, tests run, known limitations, and decisions needed.

## Stop conditions
Stop and report instead of guessing if:
- A business requirement is missing or contradictory.
- A tax, legal, payment, or shipping rule needs a decision.
- A migration could destroy or reinterpret existing data.
- A new dependency, service, provider, or paid API is needed.
- A change expands Phase 1 or alters the approved architecture.
