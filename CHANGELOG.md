# Changelog

All notable project changes should be recorded here.

## Unreleased
- **M10 (Invoice & Tax/GST Configuration):** Added `apps.store_settings` (`TaxInvoiceSettings` defaulting to non-GST per `D-034`, plus immutable `TaxInvoiceSettingsAuditLog`), added tax snapshot fields & `invoice_number` to `Order`/`OrderQuote` so historical orders are never rewritten by later tax edits, built printable owner/staff Receipt/Invoice view (`/orders/<ref>/invoice/`), and added M10 integration tests.
- **M9 (Shipping & Manual-Verification Payments):** Implemented `apps.payments` (`PaymentInstruction`, `PaymentInstructionAuditLog`, `PaymentSubmission`, `PaymentVerification`), post-approval UPI QR/intent & bank transfer display, protected payment evidence viewing, creator manual verification workflow in Unfold admin (permanently deducting reserved stock per `D-030` while hiding internal notes from customers), `ShipmentRecord` tracking, controlled post-verification fulfilment transitions, and M9 integration tests.
- **M8 (Orders & Quote Lifecycle):** Implemented `Order`, `OrderItem`, `OrderQuote`, and `OrderStatusHistory` with immutable delivery-address & item snapshots, transactional order submission, Unfold creator `Issue Final Quote` workflow (shipping + optional charges + adjustable 72h expiry per `D-033` + stock reservation/release per `D-030`), customer order history/detail & quote approve/reject views, and M8 integration tests.
- Recorded `D-033` (72-hour default quote expiry, adjustable per quote by creator, releasing reserved stock on expiry/rejection while preserving immutable quote versions).
- **M7 (Customisation Requests):** Added `CustomisationRequest` model, Pillow-validated/EXIF-stripped optional reference image upload (max 5 MB, JPEG/PNG/WebP per `D-032`), strictly owner/staff-only attachment endpoint, customer customisation submission/tracking UI, Django Unfold creator review admin with `reviewed_by`/`reviewed_at` tracking, and M7 integration tests.
- Recorded `D-032` (customisation requests allow an optional Pillow-validated JPEG/PNG/WebP reference image up to 5 MB with EXIF stripping and owner/admin-only access).
- **M6 (Wishlist & Order Preparation):** Added `apps.wishlist` (browser-local guest wishlist, authenticated `WishlistItem`, HTMX toggle, and auto-merge on sign-in per `D-031`) and `apps.orders` (`OrderPrepItem` order preparation bag strictly gated behind customer login with server-side stock validation across options and owner-scoped IDOR checks); updated artwork detail & header navigation; added M6 integration tests.
- **M5 Mobile Polish & UI Rule:** Refactored storefront header to a single-row mobile-first Alpine.js hamburger menu, updated gallery filter bar to a clean responsive grid (`search` full-width on mobile, `sort` + `Apply` aligned below), and added mandatory live-browser mobile/desktop responsiveness verification to `.agents/rules/ui-ux.md` and `.agents/workflows/test-feature.md`.
- **M5 (Storefront & Product Discovery):** Built designed creator-gallery homepage (`/`), public gallery (`/gallery/` & `/gallery/category/<slug>/`) with category pills, search, sorting, pagination, and HTMX partial updates, and artwork detail pages (`/gallery/artwork/<slug>/`) with Alpine.js gallery thumbnails, frame-option price preview, sellable stock badges, and seller-quote messaging; added M5 storefront integration tests.
- **M4 (Images & Inventory):** Added `ProductImage` with Pillow server-side JPEG/PNG/WebP validation, EXIF stripping, UUID paths, and mobile `accept="image/*"` admin inline; implemented `apps.inventory` (`InventoryItem`, `StockMovement`, and transactional `adjust`/`reserve`/`release`/`deduct` services enforcing `D-030`) with Unfold admin and sidebar navigation; added 9 new unit/integration tests.
- Recorded `D-030` (stock reservation policy: reserve on quote issuance, deduct on verified payment, release on rejection/expiry).
- **M3 (Catalogue):** Implemented `apps.catalog` (`Category`, `Product`, `ProductOption` with non-negative `price_adjustment` on top of `base_price`, and `CatalogPriceAuditLog`), server-side price/publication services, Django Unfold admin with inline options, publish/unpublish/archive actions, and sidebar navigation, plus 9 new unit/integration tests.
- Recorded `D-029` (product pricing uses `base_price` + optional non-negative `price_adjustment` for options like framing; no size variants; products may have zero options).
- **M2 (Customer Accounts):** Implemented custom email-authenticated `User` (`AUTH_USER_MODEL = "accounts.User"`), `CustomerProfile` (with optional phone and WhatsApp numbers), `CustomerAddress` (multiple India delivery addresses with single-default invariant), replaceable disposable-email validation, signed email verification required before login, password reset, cache-backed auth rate limiting, Unfold admin registrations, mobile-first templates, and 16 new unit/integration tests (25/25 total passing).
- Vendored HTMX (`2.0.4`) and Alpine.js (`3.14.9`) locally under `src/static/js/`; recorded M2 decisions for required email verification (`D-027`) and optional phone/WhatsApp fields (`D-028`).
- **M1 (Foundation):** Scaffolded Django 5.2 modular monolith in `src/`, configured Django Unfold with light green/white theme, SQLite database, local `media/` storage, split `base`/`dev`/`prod` env-driven settings, `apps.core` (`/` and `/health/`), base mobile-first template with HTMX + Alpine.js, and 9 passing M1 integration/config tests.
- Approved Pillow (`D-026`) for image handling/validation; completed baseline technical approvals for M1.
- Approved Django Unfold (`D-023`), modular monolith (`D-024`), and Docker-compatible env-based packaging (`D-025`) in the decision log.
- Approved initial database as SQLite (`D-021`) and initial media storage as local folder (`D-022`); updated decision log, architecture, deployment, overview, and SRS docs.
- Created the initial documentation baseline.
- Recorded the creator-led Phase 1 business model and known constraints.
- Marked hosting, database final approval, and some recovered questionnaire details as unresolved where evidence is incomplete.

## Changelog rules
- Add entries under `Unreleased` during development.
- Use dated/versioned headings when a release is made.
- Mention user-visible changes, migrations, security changes, and known breaking changes.
