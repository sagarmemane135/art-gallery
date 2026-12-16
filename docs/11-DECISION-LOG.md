# 11. Decision Log

This log separates user-confirmed business decisions from technical recommendations and unresolved details. Do not treat a recommendation as approved merely because it appears in this repository.

## A. User-confirmed decisions

| ID | Decision | Status |
|---|---|---|
| D-001 | Initial operation is by one creator/seller; future seller collaboration may be considered | Approved |
| D-002 | Customer customisation requests are required | Approved |
| D-003 | Customer must register/sign in before purchase/order submission; guest wishlist may be local | Approved |
| D-004 | Shipping amount may depend on location or combined factors; final amount is confirmed by seller | Approved |
| D-005 | Seller may automate confirmation only where feasible; otherwise manual confirmation is acceptable | Approved |
| D-006 | Some products need quantity stock because multiple copies of an artwork may exist | Approved |
| D-007 | Email/password account; block disposable email; allow multiple saved delivery addresses | Approved |
| D-008 | Cancellations/refunds/returns are later scope; WhatsApp support is the initial customer-support path | Approved |
| D-009 | Video uploads are excluded initially | Approved |
| D-010 | Include useful initial business analytics | Approved |
| D-011 | Desired storefront direction is modern handmade-art marketplace style | Approved |
| D-012 | No general homepage builder is required | Approved |
| D-013 | Initially only creator submits/approves listings; future seller permissions may be limited | Approved |
| D-014 | Shipping is handled through a generic/manual seller-confirmation approach initially | Approved |
| D-015 | Every order uses the seller-confirmed quote approach because shipping may vary; customer approves final amount | Approved |
| D-016 | Phase 1 payments: UPI QR/intent and bank transfer; gateway later | Approved |
| D-017 | India initially; international shipping later | Approved |
| D-018 | GST/invoice settings should be configurable | Approved |
| D-019 | Frontend direction: Django Templates + HTMX + Alpine.js | Approved |
| D-020 | WhatsApp notifications/support are desired, subject to integration feasibility and requirements | Approved with feasibility caveat |
| D-021 | Use SQLite as the initial database (keep Django ORM portable for a future PostgreSQL migration if needed) | Approved |
| D-022 | Store media uploads in a local folder (`MEDIA_ROOT`) initially (keep Django storage backend swappable for future object storage) | Approved |
| D-023 | Use Django Unfold for the administration interface (R-001) | Approved |
| D-024 | Use a Django modular monolith architecture (R-003) | Approved |
| D-025 | Keep deployment configuration Docker-compatible via environment variables; defer container/hosting manifests until hosting (U-001) is selected (R-005) | Approved |
| D-026 | Use Pillow for Django `ImageField`, upload validation, EXIF stripping, and image optimization (R-004) | Approved |
| D-027 | Require email verification during customer registration from M2 onward (console backend in dev; SMTP/provider configured via env when selected in U-007) | Approved |
| D-028 | Support optional phone number and optional WhatsApp number on `CustomerProfile` | Approved |
| D-029 | Products use `base_price` with optional creator-defined options/variants (e.g., framing) priced as a `price_adjustment` on top of `base_price`; no size variants; products may have zero options (`U-010`) | Approved |
| D-030 | Stock policy (U-004): track `available_quantity` and `reserved_quantity` per `Product`; reserve stock when creator issues a final quote, deduct permanently upon manual payment verification, and release reservation if quote is rejected or expires | Approved |
| D-031 | Guest browser-local wishlist automatically merges valid published items into the customer's account wishlist upon sign-in (U-012) | Approved |
| D-032 | Customisation requests support an optional customer-uploaded reference image (JPEG/PNG/WebP only, max 5 MB, Pillow content-validated, EXIF-stripped, UUID filename under local media; never served publicly without owner/admin check) (U-009) | Approved |
| D-033 | Quote expiry & revision policy (U-005): default quote validity is 72 hours (adjustable per quote by creator); expired or rejected quotes release reserved stock; revisions create immutable new versions (`v2`, `v3`, ...) preserving full quote history | Approved |
| D-034 | Tax/GST invoice configuration (U-006): default to non-GST (`gst_enabled=False`, standard Order Receipt, zero tax claims); admin-configurable toggle, legal name/address, optional GSTIN, tax label/rate, and footer wording, audit-logged on every change | Approved |
| D-035 | Notifications & WhatsApp scope (U-008): Phase 1 uses transactional email notifications for key order events (with `NotificationLog` and failure isolation per FR-093) plus WhatsApp click-to-chat support and pre-filled order-specific WhatsApp links; paid WhatsApp Business API automation deferred behind a clean adapter | Approved |
| D-036 | Installable mobile PWA support & mobile admin ergonomics: serve separate storefront (`/manifest.webmanifest`, `start_url: "/"`) and Seller Admin (`/admin-manifest.webmanifest`, `start_url: "/admin/"`) manifests, brand PNG icons, `/offline/` fallback, security-safe `/sw.js` (never caches `/admin/`, `/accounts/`, `/orders/`, `/payments/`, `/wishlist/`, `/media/`), mobile-first admin login UI, and anti-zoom/anti-overflow mobile CSS (`admin-mobile.css` + `site.css`) | Approved |
| D-037 | Modern Storefront & Unfold Studio UI refresh (`UI-1`–`UI-3`): 100% offline/self-hosted system editorial serif + sans typography (zero external font CDNs), Warm Alabaster & Botanical Emerald palette, mobile bottom app tab bars (Storefront + Admin), split editorial hero, matted artwork cards, interactive option pill cards, 5-step order stepper, copy-to-clipboard payment fields, and Unfold `DASHBOARD_CALLBACK` Studio Command Center with sidebar icons & status badges | Approved |
| D-038 | Customisation `needs_clarification` loop & context-aware WhatsApp FAB (`UI-5`): allow customers to reply in-app (with optional Pillow-validated photo) when a customisation request is marked `needs_clarification`, moving it back to `submitted` with a `CustomisationMessage` thread; pre-fill the floating WhatsApp button automatically with artwork/order/customisation context without overengineering per-page admin templates | Approved |

## B. Technical recommendations, not yet owner-approved

| ID | Recommendation | Status |
|---|---|---|
| R-001 | Use Django Unfold for administration | Approved (D-023) |
| R-002 | Use PostgreSQL | Superseded for initial phase by D-021 (SQLite approved initially; keep ORM portable) |
| R-003 | Use a modular monolith rather than microservices | Approved (D-024) |
| R-004 | Use Pillow for image processing | Approved (D-026) |
| R-005 | Use Docker-compatible deployment packaging | Approved (D-025; env-driven config now, container files deferred until hosting is chosen) |

## C. Unresolved decisions
| ID | Question | Why it matters |
|---|---|---|
| U-001 | Hosting provider, region, and deployment model | Cost, backups, media, operations |
| U-003 | Exact shipping calculation inputs/rules | Quote form and customer-facing breakdown |
| U-007 | Email provider and verification/reset flow | Account security and notifications |

## D. Questionnaire references needing source-text recovery
Earlier answers included `Q1 = a,b,c` and `Q6 = D`, but the exact question wording and option labels are not present in the recovered decision notes. Their meaning must not be guessed. The owner can supply the original question text later; until then, no requirement should be derived from those letters.

## E. Decision Records

### D-021: Initial Database — SQLite
- **Date:** 2026-12-15
- **Context/problem:** Need an approved database engine before Milestone M1 setup (`R-002`, `U-011`).
- **Options considered:** PostgreSQL (recommended default) vs. SQLite for initial operation.
- **Decision:** Use SQLite initially. Keep queries ORM-based and portable so migrating to PostgreSQL later requires minimal code changes. Note that SQLite concurrency limits must be respected when implementing stock/order transactions.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `00-PROJECT-OVERVIEW.md`, `01-SRS.md`, `02-ARCHITECTURE.md`, `03-DATABASE-DESIGN.md`, `08-DEPLOYMENT.md`, `NFR-005`, `NFR-008`, `NFR-010`
- **Status:** Approved

### D-022: Initial Media Storage — Local Folder
- **Date:** 2026-12-15
- **Context/problem:** Need an approved media storage approach for product images and uploaded files (`U-002`).
- **Options considered:** Cloud object storage vs. local filesystem folder.
- **Decision:** Store media files in a local folder (`MEDIA_ROOT`) initially. Keep storage access behind Django's `FileField`/`ImageField` storage API so object storage can be introduced later without rewriting models/views. If deployed to production on local disk, ensure persistent storage and backups are configured.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `02-ARCHITECTURE.md`, `06-SECURITY.md`, `08-DEPLOYMENT.md`, `FR-032`, `NFR-008`
- **Status:** Approved

### D-023 / D-024 / D-025: Admin, Architecture Style, and Packaging
- **Date:** 2026-12-15
- **Context/problem:** Confirm baseline technical recommendations (`R-001`, `R-003`, `R-005`) before starting Milestone M1.
- **Options considered:** Django Unfold vs. default/custom admin; modular monolith vs. distributed services; Docker-compatible env-based config now vs. immediate containerization.
- **Decision:** Approved Django Unfold (`D-023`), Django modular monolith (`D-024`), and Docker-compatible environment-driven configuration with container/hosting files deferred until `U-001` is decided (`D-025`).
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `02-ARCHITECTURE.md`, `08-DEPLOYMENT.md`, `FR-100`, `NFR-006`, `NFR-008`
- **Status:** Approved

### D-026: Image Processing — Pillow
- **Date:** 2026-12-15
- **Context/problem:** Django `ImageField` and upload validation/EXIF stripping require an imaging library (`R-004`).
- **Options considered:** Pillow (Django standard) vs. external image service.
- **Decision:** Use Pillow for `ImageField` support, image content/dimension validation, EXIF metadata stripping, and mobile optimization.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `02-ARCHITECTURE.md`, `06-SECURITY.md`, `FR-032`, `NFR-002`, `NFR-003`
- **Status:** Approved

### D-027 / D-028: Customer Registration Email Verification and Optional Phone/WhatsApp
- **Date:** 2026-12-15
- **Context/problem:** Needed to confirm M2 account onboarding requirements before implementing Milestone M2 (`U-007`, `03-DATABASE-DESIGN.md`).
- **Options considered:** Immediate login vs. email verification required; email-only profile vs. optional phone/WhatsApp fields.
- **Decision:** Customer registration requires email verification from M2 onward (using Django's console email backend in local development and env-configurable SMTP for production until a specific email provider is selected). `CustomerProfile` includes optional `phone_number` and `whatsapp_number` fields.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `03-DATABASE-DESIGN.md`, `04-BUSINESS-WORKFLOWS.md`, `FR-011`, `FR-013`, `NFR-003`
- **Status:** Approved

### D-029: Product Pricing & Options Model
- **Date:** 2026-12-15
- **Context/problem:** Needed to confirm variant/pricing structure before Milestone M3 (`U-010`, `FR-031`, `FR-034`).
- **Options considered:** Explicit per-variant price (e.g., sizes) vs. `base_price` + option `price_adjustment` (e.g., framing).
- **Decision:** Products do not have size variants. Each product has a `base_price` (`Decimal`). Creator-defined options/variants (such as frame adjustments) are optional and store a `price_adjustment` (`Decimal`, `>= 0`) added on top of `base_price`. Products may have zero options.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `03-DATABASE-DESIGN.md`, `FR-031`, `FR-034`
- **Status:** Approved

### D-030: Stock Reservation & Deduction Policy
- **Date:** 2026-12-15
- **Context/problem:** Needed an approved stock reservation/release policy to prevent overselling (`U-004`, `FR-024`, `FR-035`, `FR-036`).
- **Options considered:** Option A (reserve when creator issues quote, deduct on payment verification, release on rejection/expiry) vs. Option B (reserve immediately on order request).
- **Decision:** Approved Option A. `InventoryItem` tracks `available_quantity` and `reserved_quantity` per `Product`. Available-for-sale quantity is `available_quantity - reserved_quantity`. Stock is reserved when the creator issues a final quote, permanently deducted when payment is manually verified, and released if a quote is rejected or expires. All movements are transactional and logged in `StockMovement`.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `03-DATABASE-DESIGN.md`, `04-BUSINESS-WORKFLOWS.md`, `FR-024`, `FR-035`, `FR-036`, `NFR-005`, `NFR-009`, `NFR-010`
- **Status:** Approved

### D-031: Guest Wishlist Merge on Sign-In
- **Date:** 2026-12-15
- **Context/problem:** Needed to define guest-to-account wishlist transition behaviour for Milestone M6 (`U-012`, `FR-020`, `FR-021`).
- **Options considered:** Auto-merge guest local wishlist into account wishlist on sign-in vs. keep separate.
- **Decision:** Auto-merge valid published product IDs from the guest's browser-local wishlist into their authenticated `WishlistItem` records after sign-in, then clear the local list. Wishlist items never reserve stock.
- **Decision owner:** Project Owner (approved M6)
- **Impacted documents/requirements:** `04-BUSINESS-WORKFLOWS.md`, `FR-020`, `FR-021`
- **Status:** Approved

### D-032: Customisation Reference Image Uploads
- **Date:** 2026-12-15
- **Context/problem:** Needed to define whether customisation requests allow attachments and their security limits (`U-009`, `FR-041`, `06-SECURITY.md`).
- **Options considered:** Written description only vs. written description + optional reference image.
- **Decision:** Allow an optional reference image per customisation request. Restrict strictly to Pillow-validated JPEG, PNG, and WebP images (max 5 MB, max 4000×4000 px), strip EXIF metadata, save with safe UUID filenames under `media/customisations/<YYYY>/<MM>/`, and serve downloads only through an authenticated owner/admin view so private customer reference images are never publicly guessable or exposed.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `02-ARCHITECTURE.md`, `03-DATABASE-DESIGN.md`, `06-SECURITY.md`, `FR-041`, `NFR-003`, `NFR-004`
- **Status:** Approved

### D-033: Quote Expiry & Revision Policy
- **Date:** 2026-12-15
- **Context/problem:** Needed an approved quote validity and revision policy before Milestone M8 (`U-005`, `FR-058`, `D-030`).
- **Options considered:** Indefinite quotes vs. fixed expiry vs. 72-hour default with creator-adjustable expiry.
- **Decision:** Default quote validity is 72 hours, adjustable per quote by the creator. Quotes are immutable once issued; revisions supersede the prior version and create `v2`, `v3`, etc. When a quote is rejected or expires, reserved stock is released cleanly.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `01-SRS.md`, `03-DATABASE-DESIGN.md`, `04-BUSINESS-WORKFLOWS.md`, `FR-058`, `D-030`
- **Status:** Approved

### D-034: Non-GST Default & Configurable Tax/Invoice Settings
- **Date:** 2026-12-15
- **Context/problem:** Needed an owner-approved tax/GST default before Milestone M10 (`U-006`, `FR-104`, `FR-105`, `D-018`).
- **Options considered:** Hard-coded GST rate vs. non-GST default with admin-configurable tax/invoice settings.
- **Decision:** Default to non-GST (`gst_enabled=False`, `tax_rate_percent=0.00`, standard Order Receipt with no GST claims). Provide admin-configurable `TaxInvoiceSettings` (enable/disable toggle, business legal name/address, optional GSTIN, tax label, tax percentage, invoice prefix, and owner-supplied footer note) with an immutable audit log. Tax values are snapshotted onto quotes/orders so later config changes never rewrite historical orders.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `01-SRS.md`, `03-DATABASE-DESIGN.md`, `FR-104`, `FR-105`, `NFR-009`, `NFR-010`
- **Status:** Approved

### D-035: Phase 1 Notifications & WhatsApp Support Scope
- **Date:** 2026-12-15
- **Context/problem:** Needed to confirm whether Phase 1 requires a paid WhatsApp Business API or click-to-chat + email notifications (`U-008`, `FR-090`–`FR-093`, `D-020`).
- **Options considered:** Paid WhatsApp Business API now vs. transactional email notifications + WhatsApp click-to-chat & order-specific pre-filled support links behind a replaceable notification adapter.
- **Decision:** Implement transactional email notifications for key order lifecycle events (order submitted, quote issued, payment verified, payment rejected, order shipped) with a `NotificationLog` audit table and strict failure isolation so email delivery failures never corrupt order/payment state. Keep WhatsApp as click-to-chat support with pre-filled order reference links in Phase 1, and structure an adapter interface so automated WhatsApp messaging can be plugged in later if approved.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `01-SRS.md`, `02-ARCHITECTURE.md`, `07-API-DESIGN.md`, `FR-082`, `FR-090`–`FR-093`
- **Status:** Approved

### D-036: Installable Mobile PWA Support & Mobile Admin Ergonomics
- **Date:** 2026-12-15 / 2026-12-16
- **Context/problem:** Creator requested mobile PWA installability before starting Phase 1 manual UAT, and reported during real-device testing that (a) Admin PWA defaulted to `/`, (b) default Unfold admin login was not mobile-friendly, and (c) mobile browsers auto-zoomed on 14px inputs and allowed unwanted horizontal scrolling.
- **Options considered:** Plain mobile web only vs. lightweight Django-native PWA with separate Storefront/Admin manifests and targeted mobile CSS/login polish.
- **Decision:** Add lightweight, zero-extra-dependency PWA support served from `apps.core` (`/manifest.webmanifest` with `id: "/"` & `start_url: "/"`, `/admin-manifest.webmanifest` with `id: "/admin/"` & `start_url: "/admin/"`, `/sw.js`, `/offline/`), custom mobile-first `templates/admin/login.html` (`16px` email/password inputs, Show/Hide toggle, safe-area padding), and global mobile anti-zoom/anti-overflow CSS (`static/css/admin-mobile.css` via `UNFOLD["STYLES"]` + `static/css/site.css`). Enforce strict security isolation in `sw.js`: never cache authenticated, private, or dynamic HTML/media endpoints.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `05-UI-UX-GUIDELINES.md`, `06-SECURITY.md`, `12-REQUIREMENTS-TRACEABILITY.md`, `13-MANUAL-MOBILE-UAT-GUIDE.md`, `CHANGELOG.md`, `NFR-001`, `NFR-002`, `NFR-003`
- **Status:** Approved

### D-037: Offline Typography & Modern Storefront / Unfold Studio UI Refresh
- **Date:** 2026-12-16
- **Context/problem:** Creator requested a more modern boutique look for both the storefront and Unfold admin on mobile and laptop without leaving Django Templates + HTMX + Alpine.js + Django Unfold, and explicitly chose 100% offline/self-hosted system fonts (zero external font requests).
- **Options considered:** Google Fonts CDN vs. 100% offline system editorial serif + sans stacks; bare Unfold index vs. custom `DASHBOARD_CALLBACK` Creator Command Center.
- **Decision:** Keep 100% offline system typography (`--font-display` editorial serif + `--font-sans`), Warm Alabaster (`#f8f8f4`) & Botanical Emerald (`#14532d`) design system, native-style mobile bottom tab bars for both Storefront and Admin PWA, split editorial hero, matted artwork cards, interactive option cards, 5-step order stepper, one-tap copy-to-clipboard payment details, and Unfold `studio_dashboard_callback` with Material Symbols sidebar icons and status badges.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `05-UI-UX-GUIDELINES.md`, `12-REQUIREMENTS-TRACEABILITY.md`, `13-MANUAL-MOBILE-UAT-GUIDE.md`, `CHANGELOG.md`, `FR-001`–`FR-107`, `NFR-001`, `NFR-007`
- **Status:** Approved

### D-038: Customisation Clarification Reply Loop & Context-Aware WhatsApp Links
- **Date:** 2026-12-16
- **Context/problem:** When the creator marked a `CustomisationRequest` as `needs_clarification`, customers had no in-app way to respond (`FR-042`), and clicking the WhatsApp button on an artwork detail page did not include the artwork's name/price/link.
- **Options considered:** WhatsApp-only clarification vs. in-app `CustomisationMessage` reply thread + WhatsApp shortcut; per-page admin WhatsApp templates vs. automatic context-aware pre-filled messages.
- **Decision:** Approved Option A (`CustomisationMessage` thread where customers can reply with optional Pillow-validated photo whenever status is `needs_clarification`, returning status to `submitted` for creator review) plus automatic context-aware WhatsApp FAB messages on Artwork Detail (name, INR price, URL), Order Detail (order reference), and Customisation Detail (request ID & artwork) without adding unnecessary per-page admin template fields.
- **Decision owner:** Project Owner
- **Impacted documents/requirements:** `01-SRS.md`, `04-BUSINESS-WORKFLOWS.md`, `07-API-DESIGN.md`, `12-REQUIREMENTS-TRACEABILITY.md`, `13-MANUAL-MOBILE-UAT-GUIDE.md`, `FR-042`, `FR-082`, `NFR-001`
- **Status:** Approved

## F. Change control
For every new decision record:
- ID
- Date
- Context/problem
- Options considered
- Decision
- Decision owner
- Impacted requirement IDs/documents
- Status (proposed/approved/rejected/superseded)
