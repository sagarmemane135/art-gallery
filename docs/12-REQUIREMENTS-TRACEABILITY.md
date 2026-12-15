# 12. Requirements Traceability

This matrix connects requirements to planned components and tests. Update file paths and test names as implementation proceeds.

| Requirement | Planned component | Planned verification | Status |
|---|---|---|---|
| FR-001 to FR-005 | storefront | responsive browser tests, catalogue view tests | Not started |
| FR-010 to FR-015 | accounts | registration, auth, address ownership tests | Not started |
| FR-020 to FR-024 | wishlist/orders/inventory | guest local wishlist, auth gate, stock validation tests | Not started |
| FR-030 to FR-037 | catalog/inventory | admin CRUD, image validation, variant and quantity tests | Not started |
| FR-040 to FR-043 | orders/customisation | request lifecycle tests | Not started |
| FR-050 to FR-059 | orders/quotes | quote calculation, versioning, approval, snapshot tests | Not started |
| FR-060 to FR-065 | shipping/orders | shipping inclusion and quote breakdown tests | Not started |
| FR-070 to FR-077 | payments | payment instruction permissions, manual verification tests | Not started |
| FR-080 to FR-084 | orders/support | status history and WhatsApp support-link tests | Not started |
| FR-090 to FR-093 | notifications | provider adapter tests and failure handling | Not started |
| FR-100 to FR-107 | admin/settings/analytics (`src/config/settings/base.py`, `src/config/urls.py`) | `tests/integration/test_m1_foundation.py` (`test_admin_login_renders_with_unfold`, `test_admin_requires_authentication`) — FR-100 baseline implemented; FR-101 to FR-107 pending | In progress (M1) |
| FR-110 to FR-112 | architecture/access | confirm Phase 1 excludes seller portal and marketplace logic | Not started |
| NFR-001 | all UI | mobile browser test suite | Not started |
| NFR-002 | storefront/media | page and image performance checks | Not started |
| NFR-003 | security (`src/config/settings/base.py`, `src/config/settings/prod.py`) | `tests/integration/test_m1_foundation.py` (`ProductionSettingsSecurityTests`, `test_admin_requires_authentication`) — baseline config done; feature-level checks ongoing | In progress (M1) |
| NFR-004 | accounts/orders/payments | privacy/access tests | Not started |
| NFR-005 | orders/payments/inventory | transactional and consistency tests | Not started |
| NFR-006 | project architecture (`src/config/`, `src/apps/core/`) | `tests/integration/test_m1_foundation.py`, `manage.py check` — M1 modular monolith scaffolded | In progress (M1) |
| NFR-007 | all UI | accessibility checks | Not started |
| NFR-008 | infrastructure (`src/config/settings/`, `.env.example`) | `tests/integration/test_m1_foundation.py` (`test_sqlite_and_local_media_configured`, `ProductionSettingsSecurityTests`) — env-driven portable config | In progress (M1) |
| NFR-009 | admin operations | audit-log tests | Not started |
| NFR-010 | orders/inventory | snapshot and concurrency tests | Not started |

## Completion rule
A requirement is complete only when:
1. Its behaviour is implemented.
2. Acceptance criteria are met.
3. Relevant automated tests pass.
4. Authorization/security checks are complete.
5. Documentation is updated.
6. The owner accepts the milestone.

Do not mark a requirement complete based solely on generated code or a successful page render.
