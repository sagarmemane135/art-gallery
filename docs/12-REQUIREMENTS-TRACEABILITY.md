# 12. Requirements Traceability

This matrix connects requirements to planned components and tests. Update file paths and test names as implementation proceeds.

| Requirement | Planned component | Planned verification | Status |
|---|---|---|---|
| FR-001 to FR-005 | storefront (`src/apps/core/views.py`, `src/apps/catalog/views.py`, `src/templates/catalog/`, `src/static/css/site.css`) | `tests/integration/test_m5_storefront.py` — responsive homepage, published-only gallery, category/search/sort/HTMX partial, and artwork detail | Implemented (M5; pending acceptance) |
| FR-010 to FR-015 | accounts (`src/apps/accounts/`) | `tests/unit/test_accounts.py`, `tests/integration/test_m2_accounts.py` — registration, email verification, disposable-email blocking, profile, owner-scoped multiple addresses (FR-010 order gate completed in M6/M8) | Implemented (M2; pending acceptance) |
| FR-020 to FR-024 | wishlist/orders/inventory (`src/apps/wishlist/`, `src/apps/orders/`) | `tests/integration/test_m6_wishlist_and_prep.py` — guest local wishlist + auto-merge on sign-in (`D-031`), authenticated DB wishlist, login gate on order prep, cross-item stock validation, and IDOR checks | Implemented (M6; pending acceptance) |
| FR-030 to FR-037 | catalog/inventory (`src/apps/catalog/`, `src/apps/inventory/`) | `tests/unit/test_catalog.py`, `tests/unit/test_media_and_inventory.py`, `tests/integration/test_m3_catalog_admin.py`, `tests/integration/test_m4_images_inventory_admin.py` — CRUD, Pillow image validation/EXIF stripping, mobile `accept="image/*"`, no video uploads, frame options, and quantity-based stock implemented | Implemented (M3–M4; pending acceptance) |
| FR-040 to FR-043 | orders/customisation (`src/apps/orders/`) | `tests/integration/test_m7_customisations.py` — customisation submission (text + Pillow-validated optional reference image, EXIF stripped), `CustomisationMessage` Q&A clarification reply loop (`D-038`), protected owner/staff attachment access, non-customisable guard, creator review in Unfold admin | Implemented (M7 + D-038; pending acceptance) |
| FR-050 to FR-059 | orders/quotes (`src/apps/orders/`) | `tests/integration/test_m8_orders_and_quotes.py` — order submission, immutable address/item snapshots, versioned creator quotes (`v1`, `v2`, ...), adjustable 72h expiry (`D-033`), stock reservation/release (`D-030`), customer approve/reject, and IDOR checks | Implemented (M8; pending acceptance) |
| FR-060 to FR-065 | shipping/orders (`src/apps/orders/`) | `tests/integration/test_m8_orders_and_quotes.py`, `tests/integration/test_m9_payments_and_shipping.py` — India-only addresses, manual seller-quoted shipping, `ShipmentRecord` tracking, and post-verification fulfilment transitions | Implemented (M8–M9; pending acceptance) |
| FR-070 to FR-077 | payments (`src/apps/payments/`) | `tests/integration/test_m9_payments_and_shipping.py` — admin-configurable UPI QR/intent & bank transfer, post-approval display only, manual creator verification with stock deduction (`D-030`), audit logs, protected evidence, and hidden internal notes | Implemented (M9; pending acceptance) |
| FR-080 to FR-084 | orders/support (`src/apps/orders/`, `src/apps/store_settings/`) | `tests/integration/test_m8_orders_and_quotes.py`, `tests/integration/test_m11_settings_and_analytics.py` — status history, WhatsApp click-to-chat support link, and no fake self-service return/refund UI | Implemented (M8, M11; pending acceptance) |
| FR-090 to FR-093 | notifications (`src/apps/notifications/`, `src/apps/store_settings/`) | `tests/integration/test_m12_notifications.py` — transactional order lifecycle emails, masked `NotificationLog`, SMTP failure isolation (`FR-093`), order-specific WhatsApp click-to-chat links, and WhatsApp automation adapter boundary (`D-035`) | Implemented (M12; pending acceptance) |
| FR-100 to FR-107 | admin/settings/analytics (`src/config/settings/base.py`, `src/apps/store_settings/`, `src/apps/analytics/`) | `tests/integration/test_m1_foundation.py`, `tests/integration/test_m10_tax_and_invoices.py`, `tests/integration/test_m11_settings_and_analytics.py` — Unfold mobile admin, configurable store/WhatsApp/tax settings with audit log, and PII-free creator analytics dashboard | Implemented (M1, M10–M11; pending acceptance) |
| FR-110 to FR-112 | architecture/access (`src/config/urls.py`, modular monolith apps) | `tests/e2e/test_m13_e2e_and_security.py` (`test_phase_1_exclusions_not_exposed`) — confirmed Phase 1 excludes seller portal, commissions, and marketplace logic | Implemented (M13; pending acceptance) |
| NFR-001 | all UI (`src/templates/`, `src/templates/admin/login.html`, `src/static/css/site.css`, `src/static/css/admin-mobile.css`, Unfold `StackedInline`, PWA manifests) | Live Chrome mobile (`375×812`) & desktop (`1280×800`) verification + real-device mobile PWA/UAT fixes + `tests/integration/test_pwa.py` (16px anti-zoom inputs, `overflow-x: clip`, standalone PWA manifests) | Verified (M5–M13 + Mobile UAT) |
| NFR-002 | storefront/media (`src/apps/catalog/services.py`, `media_utils.py`) | Prefetched querysets, pagination (12/page), Pillow image optimization/re-encoding | Implemented (M4–M5) |
| NFR-003 | security (`src/config/settings/prod.py`, all apps) | `manage.py check --deploy` (0 errors), `tests/e2e/test_m13_e2e_and_security.py` (CSRF, IDOR, upload validation, server totals) | Verified (M1–M13) |
| NFR-004 | accounts/orders/payments (`src/apps/accounts/`, `orders/`, `payments/`, `analytics/`) | Cross-customer IDOR tests on addresses, prep bag, customisations, orders, quotes, receipts, and protected attachments; PII-free analytics & masked notification logs | Verified (M2–M13) |
| NFR-005 | orders/payments/inventory (`src/apps/orders/services.py`, `payments/services.py`, `inventory/services.py`, `notifications/services.py`) | Transactional services (`@transaction.atomic` + `select_for_update`), `Decimal` currency, SMTP failure isolation | Verified (M4, M8–M13) |
| NFR-006 | project architecture (`src/config/`, `src/apps/*`) | Modular monolith with 10 focused apps (`core`, `accounts`, `catalog`, `inventory`, `wishlist`, `orders`, `payments`, `store_settings`, `analytics`, `notifications`) and 77 automated tests | Verified (M1–M13 + PWA + UI-5/D-038) |
| NFR-007 | all UI (`src/templates/`, `src/static/css/site.css`) | Semantic HTML, skip link, explicit form labels, keyboard focus rings, 44px touch targets, non-colour status pills | Verified (M1–M13) |
| NFR-008 | infrastructure (`src/config/settings/`, `.env.example`) | Provider-neutral env-driven config, portable ORM (SQLite initially per D-021), local `MEDIA_ROOT` behind Django storage API (D-022) | Verified (M1–M13) |
| NFR-009 | admin operations (`catalog`, `inventory`, `orders`, `payments`, `store_settings`, `notifications`) | Immutable audit logs for price changes, stock movements, order status history, payment instructions, payment verifications, tax settings, and outbound notifications | Verified (M3–M13) |
| NFR-010 | orders/inventory (`src/apps/orders/`, `src/apps/inventory/`) | `tests/e2e/test_m13_e2e_and_security.py`, `tests/integration/test_m8_orders_and_quotes.py` — immutable order/item/address/quote/tax snapshots and transactional stock reservation/deduction | Verified (M4, M8–M13) |

## Completion rule
A requirement is complete only when:
1. Its behaviour is implemented.
2. Acceptance criteria are met.
3. Relevant automated tests pass.
4. Authorization/security checks are complete.
5. Documentation is updated.
6. The owner accepts the milestone.

Do not mark a requirement complete based solely on generated code or a successful page render.
