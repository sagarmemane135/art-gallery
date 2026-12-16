# 13. Manual Mobile Usability & End-to-End Testing Guide (Seller POV)

This guide walks you through running the Art Gallery application on your local Windows machine and testing every Phase 1 feature from your **mobile phone on the same Wi-Fi network**, starting from the **Seller (Creator) perspective** and completing a full end-to-end customer order and fulfilment cycle.

---

## 1. Prerequisites & Local LAN Setup

### 1.1 One-time project setup (PowerShell on your PC)
Run these commands from the repository root (`c:\Users\Admin\Documents\Projects\art-gallery`):

```powershell
# 1. Create and activate the virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create .env from template (if not already created)
Copy-Item .env.example .env
```

### 1.2 Find your PC's Wi-Fi IPv4 address
Run:
```powershell
ipconfig | Select-String -Pattern "IPv4"
```
Look for your **Wireless LAN adapter Wi-Fi** IPv4 address (for example: `192.168.0.100`).

### 1.3 Allow your mobile device in `.env`
Open `.env` and update `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` to include your PC's LAN IP (replace `192.168.0.100` if your router assigned a different IP):

```env
DJANGO_SETTINGS_MODULE=config.settings.dev
DJANGO_SECRET_KEY=local-lan-dev-secret-key-change-for-prod
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,192.168.0.100
DJANGO_CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000,http://192.168.0.100:8000
DJANGO_SQLITE_PATH=db.sqlite3
DJANGO_MEDIA_ROOT=media
DJANGO_STATIC_ROOT=staticfiles
DJANGO_TIME_ZONE=Asia/Kolkata
DJANGO_DEFAULT_FROM_EMAIL=no-reply@artgallery.local
DJANGO_EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DJANGO_EMAIL_VERIFICATION_TIMEOUT_SECONDS=86400
```

> **Why both settings matter:** Without `DJANGO_ALLOWED_HOSTS`, Django returns `400 Bad Request (DisallowedHost)`. Without `DJANGO_CSRF_TRUSTED_ORIGINS`, every form submission (admin login, creating products, submitting orders) from your phone returns `403 CSRF verification failed`.

### 1.4 Run migrations and create your Seller (Superuser) account
```powershell
python src\manage.py migrate
python src\manage.py createsuperuser
```
Enter your seller email (e.g., `creator@example.com`) and password.

### 1.5 Start the server bound to your LAN
```powershell
python src\manage.py runserver 0.0.0.0:8000
```

> **Tip — Windows Firewall:** If your phone cannot load `http://192.168.0.100:8000/health/` while on the same Wi-Fi, allow TCP port `8000` on your **Private** Windows network profile (or accept the Windows Defender Firewall prompt when Python starts).
>
> **Tip — Email verification & order emails in local dev:** Because `DJANGO_EMAIL_BACKEND` uses Django's `console.EmailBackend`, every verification email and order notification prints directly in your PC's PowerShell terminal. Keep that terminal visible while testing!
>
> **Tip — Dual-session mobile testing:** On your phone, use your **normal browser tab** for **Seller Admin** (`/admin/`) and an **Incognito / Private tab** (or a second browser) for the **Customer Storefront** (`/`) so you can switch between Seller and Customer without logging out each time.

---

## 2. Mobile URLs Quick Reference

Replace `<LAN_IP>` with your PC's Wi-Fi IP (e.g., `192.168.0.100`):

| Role | Screen | URL |
|---|---|---|
| Health Check | Server connectivity check | `http://<LAN_IP>:8000/health/` |
| Seller | Django Unfold Admin | `http://<LAN_IP>:8000/admin/` |
| Seller | Creator Analytics Dashboard | `http://<LAN_IP>:8000/admin/analytics/` |
| Customer | Storefront Home | `http://<LAN_IP>:8000/` |
| Customer | Gallery / Catalogue | `http://<LAN_IP>:8000/gallery/` |
| Customer | Register / Login | `http://<LAN_IP>:8000/accounts/register/` / `/accounts/login/` |
| Customer | Wishlist | `http://<LAN_IP>:8000/wishlist/` |
| Customer | Order Prep Bag | `http://<LAN_IP>:8000/orders/prepare/` |
| Customer | My Orders | `http://<LAN_IP>:8000/orders/` |
| Customer | My Customisations | `http://<LAN_IP>:8000/orders/customisations/` |

---

## 3. Multi-Phase Manual Testing Plan (Seller POV → End-to-End)

Use synthetic test data only (fake names, addresses, and UTRs). As you complete each phase on your phone, evaluate **visual polish, tap ergonomics, scroll behaviour, form clarity, and business-rule correctness**.

---

### Phase 0: Connectivity & Mobile Admin Shell Check
**Goal:** Confirm the phone reaches the server cleanly and Django Unfold is comfortable to navigate on a small screen.

1. On your mobile browser, open `http://<LAN_IP>:8000/health/` → expect `{"status": "ok"}`.
2. Open `http://<LAN_IP>:8000/admin/` and log in with your superuser credentials.
3. Tap the mobile menu/hamburger icon and verify the Unfold sidebar groups appear:
   - **Catalogue**, **Inventory**, **Orders**, **Payments**, **Analytics**, **Store Settings**, **Customers**.
4. **Usability check:** Confirm light-green & white palette, no awkward horizontal overflow, readable labels, and easy thumb-reach for navigation.

---

### Phase 0B: Install as a Mobile PWA (Optional before Phase 1)
**Goal:** Install Art Gallery onto your phone's home screen for a full-screen standalone app experience.

- **On iOS (Safari):**
  1. Open `http://<LAN_IP>:8000/admin/` (for a Seller Admin icon) or `http://<LAN_IP>:8000/` (for Storefront).
  2. Tap the **Share** button → **Add to Home Screen** → **Add**.
  3. Launch from your home screen icon and confirm it opens full-screen without Safari's address bar.
- **On Android (Chrome) over local HTTP (`http://172.20.10.4:8000`):**
  - *Note:* Android Chrome requires HTTPS for the native **Install App** prompt. In production (HTTPS) it works automatically. To enable full PWA install over your local hotspot right now:
    1. Open `chrome://flags/#unsafely-treat-insecure-origin-as-secure` in Android Chrome.
    2. Set it to **Enabled** and enter `http://172.20.10.4:8000` in the text box, then tap **Relaunch**.
    3. Open `http://172.20.10.4:8000/` (or `/admin/`), tap the **⋮ menu → Install app / Add to Home screen → Install**.
    4. Long-press the installed home-screen icon to test quick shortcuts (**Seller Admin**, **Browse Gallery**, **My Orders**).

---

### Phase 1: Store Settings, WhatsApp Support, Tax/Invoice & Payment Instructions
**Goal:** Configure the store as a real creator would before listing artworks.

1. **Store Profile & WhatsApp** (`Store Settings → Store Profile & WhatsApp`):
   - Add/edit the singleton record:
     - `Store name`: e.g., *Studio Viridis Art Gallery*
     - `Hero eyebrow`, `Hero heading`, `Hero subheading`: enter your gallery tagline.
     - `WhatsApp number`: e.g., `+919876543210` (synthetic test number)
     - `WhatsApp default message`, `Support email`, `Support phone`, `Support hours note`.
   - Tap **Save**.
   - Open `http://<LAN_IP>:8000/` in another tab and confirm the homepage hero and WhatsApp support link reflect your changes immediately.
2. **Tax & Invoice Settings** (`Store Settings → Tax & Invoice Settings`):
   - Confirm default is **non-GST** (`GST enabled` unchecked, `Tax rate percent = 0.00`).
   - Fill `Business legal name`, `Business address`, `Invoice prefix` (e.g., `AG-`), and `Footer note`. Keep `GST enabled` unchecked for the non-GST test.
   - Tap **Save**.
   - Open `Store Settings → Tax Settings Audit Log` and verify an immutable audit entry was created showing your user and changed fields.
3. **Payment Instructions** (`Payments → Payment Instructions`):
   - Add a **UPI** instruction (`Display name`, `Method = UPI`, `UPI ID`, `Payee name`, optionally upload a test QR image from your phone, `Is active = True`).
   - Add a **Bank Transfer** instruction (`Display name`, `Method = Bank Transfer`, `Bank name`, `Account holder name`, `Account number`, `IFSC`, `Is active = True`).
   - Open `Payments → Payment Audit Log` and confirm both creations are logged.

---

### Phase 2: Catalogue Creation — Categories, Products, Options & Mobile Photo Upload
**Goal:** Test the creator's daily workflow of adding artworks directly from a phone.

1. **Create Categories** (`Catalogue → Categories → Add Category`):
   - Create 2 active categories, e.g., *Original Paintings* (`display_order = 1`) and *Handmade Prints* (`display_order = 2`).
   - Confirm `slug` auto-populates as you type `name`.
2. **Create a Product from Mobile** (`Catalogue → Products → Add Product`):
   - Fill `Name`, `Category`, `Description`, `Base price` (e.g., `2500.00`), check `Is customisable`, and set `Publication status = Draft` initially.
   - Scroll to **Product Images** (StackedInline):
     - Tap **Add another Product image**.
     - Tap the file picker (`accept="image/*"`) and **take a photo with your phone camera or pick from your phone gallery** (JPEG/PNG/WebP, under 8 MB).
     - Enter `Alt text`, check `Is primary`, `Display order = 1`.
     - Optionally add a second image (`Display order = 2`).
   - Scroll to **Product Options** (StackedInline):
     - Add an option: `Label = Frame`, `Value = Natural Teak Frame`, `Price adjustment = 800.00`, `Is active = True`.
     - Add a second option: `Label = Frame`, `Value = Unframed Canvas`, `Price adjustment = 0.00`, `Is active = True`.
   - Tap **Save**.
3. **Publish & Price Audit Checks**:
   - In `Catalogue → Products`, select your draft product and run action **`Publish selected products`**.
   - *(Optional negative check)* Create a second draft product with **no image**, try `Publish selected products`, and verify the error message prevents publishing without an image.
   - Edit your published product's `Base price` (e.g., `2500.00` → `2750.00`), save, then check `Catalogue → Price Audit Log` to confirm the old and new prices were recorded.

---

### Phase 3: Inventory & Stock Management
**Goal:** Verify quantity-based stock tracking and mandatory adjustment reasons.

1. Open `Inventory → Stock Levels → Add Inventory Item`:
   - Select your published product.
   - Set `Available quantity = 3`, `Adjustment reason = Initial studio stock`.
   - Tap **Save**.
   - Confirm the list shows `Available = 3`, `Reserved = 0`, `Sellable = 3`.
2. Check `Inventory → Stock Movements` to confirm an immutable movement row exists.
3. *(Optional negative check)* Edit the stock level to `4` **without** filling `Adjustment reason` → confirm validation blocks saving until a reason is entered.

---

### Phase 4: Customer Storefront Experience, Guest Wishlist & Registration (Incognito Tab)
**Goal:** See how your store looks and feels to a mobile buyer.

1. Open an **Incognito / Private** tab on your phone and visit `http://<LAN_IP>:8000/`.
2. Check the homepage layout, featured artworks, mobile navigation menu, and WhatsApp support CTA.
3. Go to `/gallery/`:
   - Test search, category filter, and availability/customisable filters (HTMX partial updates without full-page flicker).
4. Open your artwork detail page (`/gallery/artwork/<slug>/`):
   - Inspect image gallery swiping/switching, price display, frame options, stock badge, and customisation callout.
5. **Guest Wishlist & Login Gate**:
   - Tap **Add to Wishlist** while logged out → visit `/wishlist/` and confirm it appears (stored locally in browser).
   - Tap **Add to Order Bag** / checkout CTA → confirm it redirects you to login/register (guests cannot order).
6. **Customer Registration & Disposable Email Check**:
   - Visit `/accounts/register/`.
   - *(Negative check)* Try registering with `test@mailinator.com` → confirm disposable email is rejected.
   - Register with a synthetic email (e.g., `buyer1@example.com`) and password.
   - Look at your **PC PowerShell terminal** where `runserver` is running: copy/type the verification URL path `/accounts/verify-email/<uid>/<token>/` into your mobile browser at `http://<LAN_IP>:8000/accounts/verify-email/...`.
   - Confirm email verification succeeds and log in.
   - Visit `/wishlist/` → confirm your guest wishlist item **auto-merged** into your account wishlist.
7. **Profile & Delivery Addresses**:
   - Open `/accounts/profile/` and optionally add a phone/WhatsApp number.
   - Open `/accounts/addresses/new/` and save 2 delivery addresses (mark one as default).

---

### Phase 5: Customisation Request Flow (Customer → Seller → Customer)
**Goal:** Test custom artwork inquiry and protected reference image handling.

1. **Customer (Incognito tab):**
   - On your customisable artwork detail page, tap **Request Customisation**.
   - Enter customisation notes (e.g., *"Can you add warmer gold tones?"*) and upload a reference photo from your phone.
   - Submit and verify it shows as **Pending Review** under `/orders/customisations/`.
2. **Seller (Admin tab):**
   - Open `Orders → Customisation Requests`.
   - Tap the new request, tap **`View reference image`** to confirm the protected image opens for the admin.
   - Change `Status` (e.g., `Accepted` or `Needs Clarification`), write a `Creator response`, and tap **Save**.
3. **Customer (Incognito tab):**
   - Refresh `/orders/customisations/` and confirm the seller's status and response are visible.

---

### Phase 6: Order Request, Seller Final Quote & Customer Approval
**Goal:** Verify the core Phase 1 quote-before-payment workflow and stock reservation.

1. **Customer (Incognito tab):**
   - Open your artwork detail page, pick a frame option (e.g., *Natural Teak Frame*), and add quantity `1` to your **Order Prep Bag** (`/orders/prepare/`).
   - Proceed to submit order request (`/orders/submit/`): select a delivery address, add a customer note, and submit.
   - Confirm order status is **Submitted — Pending Review** and payment is **not** requested yet.
   - Check your PC terminal for the order-submitted email output.
2. **Seller (Admin tab):**
   - Open `Orders → Orders & Quotes`.
   - Tap **`Issue quote`** on the new order (or open the order to inspect the address snapshot and **`Open WhatsApp chat`** link, then tap `Issue quote`).
   - Enter `Shipping amount` (e.g., `250.00`), optional `Extra charges` (e.g., `0.00`), `Notes` (e.g., *"Insured flat-pack courier to Mumbai"*), and `Validity hours` (default `72`).
   - Submit the quote.
   - **Verify Stock Reservation:** Open `Inventory → Stock Levels` and confirm `Available = 3`, `Reserved = 1`, `Sellable = 2`.
   - Check your PC terminal for the quote-issued email output.
3. **Customer (Incognito tab):**
   - Refresh `/orders/<ORDER_REF>/`.
   - Verify the itemized quote (`v1`) shows items subtotal, shipping, grand total, expiry timestamp, and **Approve Quote** / **Reject Quote** buttons.
   - Tap **Approve Quote**.
   - *(Optional revision test)* On a second test order, tap **Reject Quote** → confirm reserved stock returns to `0` in Admin → then have Seller tap **`Revise quote`** to issue `v2` and approve `v2`.

---

### Phase 7: UPI / Bank Transfer Submission & Manual Seller Verification
**Goal:** Confirm no false "paid" states occur before manual verification, and stock deducts only upon verification.

1. **Customer (Incognito tab):**
   - After approving the quote, tap **Proceed to Payment** (`/payments/submit/<ORDER_REF>/`).
   - Verify your active UPI ID / QR image and Bank Transfer details render clearly on mobile.
   - Choose `UPI` (or `Bank Transfer`), enter a synthetic reference (e.g., `UTR123456789012`), upload a test screenshot from your phone, and submit.
   - Confirm order status becomes **Payment Submitted — Pending Verification** (never "Paid").
2. **Seller (Admin tab):**
   - Open `Payments → Payment Submissions`.
   - Tap the pending submission → tap **`View evidence image`** to check the protected screenshot → tap **`Verify / Reject`**.
   - Choose **`Verified`**, enter an internal note (e.g., *"Checked bank statement — synthetic test"*), and submit.
   - **Verify all 3 side effects:**
     1. Order status is now **Payment Verified**.
     2. `Inventory → Stock Levels` now shows `Available = 2`, `Reserved = 0`, `Sellable = 2` (permanently deducted), with a new row in `Stock Movements`.
     3. PC terminal logged the payment-verified email notification.

---

### Phase 8: Fulfilment, Shipment Tracking, Receipt & Notification Audit
**Goal:** Complete the order lifecycle and verify the printable receipt and audit logs.

1. **Seller (Admin tab):**
   - Open the order in `Orders → Orders & Quotes`.
   - Scroll to **Shipment Records** inline, enter `Carrier name` (e.g., *Blue Dart*), `Tracking number`, optional `Tracking URL`, `Dispatched at`, and tap **Save**.
   - Return to `Orders → Orders & Quotes` list, select the order, and run actions step by step:
     1. `Mark selected orders as Processing`
     2. `Mark selected orders as Shipped` *(check PC terminal for shipped email notification)*
     3. `Mark selected orders as Delivered`
     4. `Mark selected orders as Closed`
2. **Customer (Incognito tab):**
   - Open `/orders/<ORDER_REF>/` → verify full status history, shipment tracking details, and the pre-filled **WhatsApp Support for this Order** button.
   - Tap **View / Print Receipt** (`/orders/<ORDER_REF>/invoice/`) → confirm it renders as a clean **Order Receipt** (non-GST default, zero invented GST claims) with your configured business legal name, address, and footer note.
3. **Seller (Admin tab):**
   - Open `Orders → Notification Logs` → confirm emails are logged with **masked recipient addresses** (privacy check).

---

### Phase 9: Creator Analytics Dashboard
**Goal:** Check business visibility from mobile.

1. Open `Analytics → Creator Dashboard` (`http://<LAN_IP>:8000/admin/analytics/`).
2. Verify on mobile:
   - KPI cards (total orders, verified revenue, pending quotes/payments, customisation requests) stack cleanly.
   - Order status breakdown and low-stock alerts are readable without horizontal clipping.
   - Confirm no customer email/address/phone PII is exposed on the analytics dashboard.

---

## 4. Mobile Usability Review Checklist (Notes to Capture)

As you test each phase on your phone, note any friction in these areas:

| Area | What to check | Pass / Notes |
|---|---|---|
| Admin navigation | Sidebar drawer opens/closes smoothly; quick to jump between Orders, Payments, Products | |
| Form ergonomics | Text inputs, number keypads for prices/shipping, date/time pickers, Save buttons easy to reach | |
| Phone photo upload | Camera / gallery upload works smoothly for Product Images, QR image, Reference image, Payment evidence | |
| Tables & lists | Changelists in Unfold scroll cleanly without breaking layout; action dropdowns usable | |
| Storefront look & feel | Typography, spacing, image aspect ratios, card grid, HTMX filters feel polished on mobile | |
| Status & copy clarity | Customer always understands "Quote pending", "Approve before paying", "Payment pending verification" | |
| WhatsApp links | Clicking WhatsApp support / order-specific links opens WhatsApp with pre-filled text | |

---

## 5. Manual UAT Execution Log

- **Test Environment:** Local Django dev server (`0.0.0.0:8000`) accessed from real mobile device over mobile hotspot LAN (`http://172.20.10.4:8000`)
- **Tester Role:** Creator / Seller + End-to-End Customer verification

| Phase | Scope | Status | Verified Date | Findings / Notes |
|---|---|---|---|---|
| Phase 0 | Connectivity (`/health/`) & Mobile Admin Shell (`/admin/`) | **Pass (Verified)** | 2026-12-15 | Mobile device connected over hotspot LAN (`172.20.10.4:8000`); health check, Unfold admin login, sidebar groups, and mobile layout verified. |
| Phase 1 | Store Profile, WhatsApp, Tax/Invoice & Payment Instructions | Pending | — | |
| Phase 2 | Categories, Products, Options & Mobile Photo Upload | Pending | — | |
| Phase 3 | Inventory & Stock Levels | Pending | — | |
| Phase 4 | Storefront, Guest Wishlist & Customer Onboarding | Pending | — | |
| Phase 5 | Customisation Request & Seller Review | Pending | — | |
| Phase 6 | Order Request, Seller Final Quote & Customer Approval | Pending | — | |
| Phase 7 | UPI / Bank Payment Submission & Manual Verification | Pending | — | |
| Phase 8 | Fulfilment, Shipment Tracking, Receipt & Notification Logs | Pending | — | |
| Phase 9 | Creator Analytics Dashboard | Pending | — | |

---

## 6. Mobile UAT Feedback & Fix Log

All real-device usability feedback, root causes, and fixes applied during manual testing are tracked here so nothing is lost:

| ID | Date | Phase | User Feedback / Issue | Root Cause | Fix Applied | Verification |
|---|---|---|---|---|---|---|
| UAT-01 | 2026-12-15 | Setup | Switched PC network to mobile hotspot | New Wi-Fi IP (`172.20.10.4`) not in `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` | Updated `.env` to include `172.20.10.4` alongside `192.168.0.100` | Verified in Phase 0 |
| UAT-02 | 2026-12-15 | Pre-Phase 1 | Requested installable mobile PWA for better UX | App had no manifest, icons, or service worker | Added `D-036`: `/manifest.webmanifest`, `/sw.js` (security-safe, never caches auth/private routes), `/offline/`, and Pillow-generated PNG icons (`192`, `512`, `180`) | `test_pwa.py` passing |
| UAT-03 | 2026-12-15 | Phase 0B | Installed Admin PWA opened `/` instead of `/admin/` | Admin and Storefront shared one manifest with `start_url: "/"` | Added dedicated `/admin-manifest.webmanifest` (`id: "/admin/"`, `start_url: "/admin/"`, seller shortcuts) and pointed `UNFOLD["SITE_FAVICONS"]` to it | `test_pwa.py` passing |
| UAT-04 | 2026-12-16 | Phase 0B | Admin login page UI not mobile-friendly | Default Unfold login had flat layout, `14px` text inputs, `type="text"` username, no Show/Hide password toggle, and floating top link | Built mobile-first `src/templates/admin/login.html` with card layout, PWA safe-area padding, `16px`/`50px` inputs, `type="email"` + `inputmode="email"`, Alpine.js Show/Hide password toggle, and `52px` CTA | `test_pwa.py` passing |
| UAT-05 | 2026-12-16 | Phase 0B | App auto-zoomed on mobile and caused unwanted horizontal scrolling | Unfold `14px` inputs trigger mobile browser auto-zoom on focus; wide admin elements/double-tap caused viewport zoom/scroll | Added `src/static/css/admin-mobile.css` (via `UNFOLD["STYLES"]`) + updated `src/static/css/site.css` (`16px` inputs on mobile, `touch-action: manipulation`, `overflow-x: clip`, `.results` inner horizontal scroll) and bumped SW cache to `v2` | `test_pwa.py` passing |
| UAT-06 | 2026-12-16 | Phase 2 (Categories) | Catalogue Category list table looked cramped / not mobile-friendly | Multi-column `#result_list` HTML table squished on narrow screens (compounded by `td, th { overflow-wrap: anywhere }`) | Removed mid-word table wrapping and transformed all Unfold `#result_list` changelists into stacked white mobile cards (`Label : Value` rows + top-right checkbox + pill action buttons) via `admin-mobile.css` + `admin-mobile.js` (SW cache `v3`) | `test_pwa.py` passing |
| UAT-07 | 2026-12-16 | Phase 2 (Add Forms) | Admin Add/Change forms needed mobile UI/UX upgrade to match login & card lists | Default Unfold form rows had tight padding, small controls/checkboxes, basic file inputs, and compact save buttons on mobile | Upgraded all mobile `.aligned.form-rows`, `.inline-related` cards, camera/file upload drop-style inputs (`52px` dashed light-green), `48px` inputs/selects/related buttons, `22px` checkboxes, full-width green-tinted `Add another` buttons, and `52px` Save CTA with PWA safe-area padding in `admin-mobile.css` (SW cache `v4`) | `test_pwa.py` passing |
| UAT-08 | 2026-12-16 | Phase 2 (Add Category) | `Is active` boolean toggle looked squished/misaligned on mobile | Blanket `22px × 22px` checkbox rule squished Unfold's `rounded-full` pill toggle switch (`w-8 h-5`) and displaced its `::after` sliding dot | Replaced blanket checkbox resize with a clean `44px × 24px` native-style pill toggle (`18px` knob, `3px` → `23px` slide) aligned side-by-side with its label on mobile in `admin-mobile.css` (SW cache `v5`) | `test_pwa.py` passing + Chrome `375×812` verified |
| UAT-09 | 2026-12-16 | Full 10-screen Chrome Audit | Live `375×812` Chrome DevTools sweep found (1) boolean toggle + `help_text` overlap on `Is customisable` & `Gst enabled`, and (2) narrower `Adjustment reason` input on Inventory Add | `.grow` wrapped both checkbox and multi-line `help_text` inside a flex row; custom form `CharField` lacked explicit `width: 100%` | Converted mobile toggle rows to a 2-column CSS Grid (`1fr auto`) with `display: contents` on `.grow` so the switch aligns right on row 1 and `help_text` spans full width on row 2; enforced `width: 100%` on all mobile form inputs in `admin-mobile.css` (SW cache `v6`) | Verified PASS in Chrome `375×812` |
| UAT-10 | 2026-12-16 | Storefront UI/UX Review | Storefront navbar, gallery toolbar, and customer forms felt plain/crowded on mobile & laptop | 8+ inline nav links crowded desktop header; only `text`/`email`/`password` inputs were styled; auth forms lacked visual elevation and password Show/Hide toggle | Redesigned `base.html`, `accounts/login.html`, `accounts/register.html`, and `site.css` with 3-zone navbar (studio mark, active pills, Alpine.js Account dropdown on desktop, grouped card sheet on mobile, single-row 375px flex header), unified `48px`/`16px` inputs + dashed file upload boxes + password Show/Hide toggle, full-width mobile hero CTAs, and elevated gallery filter toolbar & artwork cards (SW cache `v8`) | Verified PASS in Chrome `375×812` & `1280×800` + 73/73 tests |
| UAT-11 | 2026-12-16 | Phase 2 (Product Form) | Product admin form lacked existing uploaded image preview and needed cleaner structure | `ProductImageInline` showed only raw file path without thumbnail; `ProductAdmin` had one flat ungrouped field list; long UUID filenames clipped slightly on mobile | Added `image_preview` (`112×112` clickable thumbnail) on `ProductImageInline`, live client-side preview on new file selection in `admin-mobile.js`, `primary_thumbnail` column on `ProductAdmin.list_display`, 3 clean fieldsets (*Artwork Details*, *Pricing & Customisation*, *Publication & Timestamps*), and `.file-upload` wrapping in `admin-mobile.css` (SW cache `v10`) | Verified PASS in Chrome `375×812` & `1280×800` + M4/full tests |
| UAT-12 | 2026-12-16 | UI-1, UI-2, UI-3 Modernization | Requested modern boutique UI/UX across both Storefront and Unfold Admin (mobile & laptop, 100% offline fonts) | Flat wireframe look, no mobile bottom navigation, plain Unfold `/admin/` index, no visual order stepper or copy-to-clipboard payment UX | Executed `D-037`: Warm Alabaster + Botanical Emerald palette + offline serif/sans typography, Storefront & Admin mobile bottom tab bars, Split Editorial Hero + Spotlight, 3-step ordering cards, matted artwork cards, interactive option pill cards, 5-step order stepper, UPI/Bank Copy buttons, and Unfold Studio Command Center (`/admin/`) with Material Symbols sidebar icons & status badges (SW cache `v13`) | Verified PASS in Chrome `375×812` & `1280×800` + 75/75 tests |
| UAT-13 | 2026-12-16 | Storefront & Admin Polish | (1) Replace footer WhatsApp button with round WhatsApp icon; (2) remove `Apply` button on gallery filter so search/sort auto-apply; (3) show Admin mobile bottom nav with clear labels across all admin screens | Footer text button felt clunky; gallery required clicking `Apply`; Unfold inner pages didn't inherit `base_site.html` footer block | Added floating round `#25D366` WhatsApp FAB (`base.html` + `site.css`), wired HTMX debounced auto-search (`350ms`) & auto-sort (`change`) without visible `Apply` button (`gallery_list.html`), and auto-injected Mobile Creator Bottom Nav (`Studio`, `Orders`, `Artworks`, `Payments`) across all authenticated `/admin/*` pages via `admin-mobile.js` (SW cache `v14`) | Verified PASS in Chrome `375×812` & `1280×800` + M5/M11/PWA tests |
| UAT-14 | 2026-12-16 | Admin `/admin/orders/order/` Desktop Nav | On `/admin/orders/order/` on desktop, navigation links disappeared when Unfold's left sidebar was collapsed | Unfold persisted `sidebarOpen="0"` in `localStorage` from mobile drawer toggling, leaving desktop inner pages with only a tiny unlabeled `dock_to_right` icon | Added persistent Desktop Top Quick-Nav Pills (`Studio`, `Orders`, `Artworks`, `Payments`) inside `#header-inner` via `admin-mobile.js` + `admin-mobile.css` (SW cache `v15`) so navigation is always visible on desktop even when the sidebar is collapsed | Verified PASS in Chrome `1280×800` & `375×812` |
| UAT-15 | 2026-12-16 | Creator Analytics Dashboard (`/admin/analytics/`) | Analytics dashboard used raw inline gray boxes and needed modern UI matching the Studio Command Center; days filter pills wrapped unevenly on mobile | Original M11 template had inline styles, plain bullet lists, and `inline-flex` wrap created an orphan pill on narrow screens | Redesigned `src/templates/admin/analytics/dashboard.html` + `admin-mobile.css` with Studio header, single-row 4-segment mobile/desktop period switcher (`7 Days`, `30 Days`, `90 Days`, `All`), featured emerald Verified Revenue card, 6 icon-labeled KPI cards, ranked artwork lists, and color-coded Inventory Health pills (SW cache `v18`) | Verified PASS in Chrome `375×812` + M11 tests |
| UAT-16 | 2026-12-16 | Inventory Stock Levels (`/admin/inventory/inventoryitem/`) | Requested compact product preview image on Inventory items without increasing card height | `InventoryItemAdmin` only displayed plain text product name | Added prefetched `product_with_thumb` (`34×34px` rounded thumbnail inline beside the product name in the card header — zero extra rows) in `src/apps/inventory/admin.py` + `admin-mobile.css` (SW cache `v19`) | Verified PASS in Chrome `375×812` + M4 tests |
| UAT-17 | 2026-12-16 | Storefront Mobile Menu | Remove `"Menu"` text (hamburger icon only) and open as a right-side slide-over sidebar drawer like Admin; fixed drawer trapped behind hero | `backdrop-filter` on `.site-header` trapped `position: fixed` drawer; `height: 100dvh` needed desktop `height: auto` reset | Converted `.menu-toggle` to `44×44px` icon-only hamburger, right-side full-height slide-over drawer (`z-index: 100`, backdrop `z-index: 95`), removed `backdrop-filter` containing block on `.site-header`, and reset `height: auto` at `>= 960px` (`base.html` + `site.css`, SW cache `v22`) | Verified PASS in Chrome `375×812` & `1280×800` + M5/PWA tests |
| UAT-18 | 2026-12-16 | Storefront Gallery Filter Toolbar | Gallery filter bar felt plain with raw OS `<select>` and disconnected pills; mobile filter card took too much vertical space | Category pills and filter form were bulky on mobile | Compacted mobile gallery filter to slim horizontal category pills + one 42px row (Search + compact `Newest` / `Price ↑` / `Price ↓` sort pill) while keeping elevated card toolbar on desktop (`gallery_list.html` + `site.css`, SW cache `v24`) | Verified PASS in Chrome `375×812` & `1280×800` + M5 tests |
| UAT-19 | 2026-12-16 | Storefront Gallery Pagination | `Page 1 of 2` pagination felt too bulky on mobile; requested compact `< 1 2 >` numbered pagination | Large prev/next buttons + text label took unnecessary space | Replaced with minimal centered `36×36px` numbered pagination pills (`‹ 1 2 ›`) with Botanical Emerald active page pill and HTMX partial swaps (`product_grid.html` + `site.css`, SW cache `v26`) | M5 tests passing |
| UAT-20 | 2026-12-16 | Profile Hub, Artwork Detail, Customisations Q&A & WhatsApp FAB (`UI-5`, `D-038`) | Profile felt sparse/redundant; customisation button text clipped on mobile; View Details needed boutique UX; top instructional copy added clutter; customer could not reply to `needs_clarification`; WhatsApp FAB lacked artwork context | Single-column Profile duplicated Addresses link; `.btn` lacked wrapping guard; `CustomisationRequest` had no reply thread; FAB used static link | Redesigned Profile into 2-column Account Hub with live shortcut tiles; added `.btn` wrap guard; upgraded Artwork Detail with sticky desktop gallery, Alpine `- 1 +` quantity stepper, full-width icon Wishlist button, and studio trust cards; removed redundant top `<p class="lead">` copy; added `CustomisationMessage` in-app `needs_clarification` reply loop + protected attachment (`D-038`, migration `orders.0006`); made floating WhatsApp FAB context-aware on Artwork, Order, and Customisation pages (SW cache `v29`) | 77/77 tests + Chrome `375×812` & `1280×800` |
