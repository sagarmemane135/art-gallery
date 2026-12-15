# Architecture Rules

- Read `docs/02-ARCHITECTURE.md` and `docs/11-DECISION-LOG.md` before architecture changes.
- Use a Django modular monolith.
- Use Django Templates + HTMX + Alpine.js.
- Use Django Unfold for admin.
- Do not introduce React, Next.js, microservices, Kubernetes, or new infrastructure without explicit approval.
- Keep domain logic out of templates and avoid duplicating business rules between normal and HTMX views.
- Keep order request, quote, quote approval, payment verification, and fulfilment separate.
- Preserve historical order and quote snapshots.
- Do not implement future marketplace features speculatively.
