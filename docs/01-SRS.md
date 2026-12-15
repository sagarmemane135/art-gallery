# 01. Software Requirements Specification (SRS)

## 1. Purpose
This document defines the business, functional, non-functional, and operational requirements for the first release of the Art Gallery website.

## 2. Scope
A creator-led online art store, initially operated by one creator in India. It supports product discovery, customer accounts, customisation requests, seller-confirmed order pricing, manual payment verification, shipping charge inclusion, and order management.

The design should leave a reasonable path to multi-seller capabilities, but multi-seller operations are not part of Phase 1.

## 3. Terminology
- **Creator/Seller:** The business owner operating the gallery.
- **Customer:** A registered user placing an order.
- **Guest:** A visitor who has not registered.
- **Product/Artwork:** An item offered for sale.
- **Variant/Option:** A configurable product choice such as size, finish, or other creator-defined option. Exact variant dimensions must be configured by the creator.
- **Customisation request:** Customer-provided requirements that the creator must review.
- **Order request:** Customer's submitted intent to purchase. It is not yet a confirmed payable order.
- **Final quote:** Seller-confirmed total including product amount and shipping, plus applicable configured taxes/charges.
- **Payment evidence:** Customer-submitted reference or screenshot. It is not proof of settlement until verified by the seller.
- **Phase 1:** Initial creator-operated release.

## 4. User roles and access
### 4.1 Guest
- Browse the public catalogue and product details.
- Maintain a local wishlist where supported by the browser.
- Cannot complete purchase/order submission without registration.
- Can navigate to registration/login.

### 4.2 Registered customer
- Register and sign in using email and password.
- Disposable/temporary email addresses must be blocked.
- Manage profile and multiple delivery addresses.
- Browse and maintain wishlist.
- Submit order requests and customisation details.
- Review the seller's final quote.
- Approve or reject the quote.
- View order history and order status.
- Submit payment reference/evidence where enabled.
- Contact the seller using the configured WhatsApp support link.

### 4.3 Creator/administrator
- Access Django Unfold admin.
- Manage catalogue, categories, product images, pricing, variants/options, and stock.
- Review customisation requests.
- Manage order requests and issue final quotes.
- Configure shipping amount/approach for each order.
- Record payment status and verification.
- Manage fulfilment and order statuses.
- Configure store/payment/contact/tax/invoice settings.
- View analytics and operational reports.
- Initially, only the creator has listing submission and approval authority.

## 5. Functional requirements

### 5.1 Public storefront
**FR-001:** The site shall provide a responsive, mobile-first storefront.

**FR-002:** Visitors shall be able to browse the published catalogue without signing in.

**FR-003:** Visitors shall be able to view product details, images, price information, available options, and availability.

**FR-004:** The storefront shall provide catalogue navigation and filtering/search appropriate to the final catalogue structure.

**FR-005:** The homepage shall use a designed template and configurable content/settings where needed. A generic homepage builder is not required.

### 5.2 Customer registration and account
**FR-010:** A customer must register or sign in before submitting a purchase/order request.

**FR-011:** Registration shall use email and password.

**FR-012:** Disposable/temporary email addresses shall be blocked using a maintained validation approach. The implementation must document limitations and avoid claiming perfect detection.

**FR-013:** Customers shall be able to manage their profile.

**FR-014:** Customers shall be able to save and select multiple delivery addresses.

**FR-015:** Customer data and addresses shall be accessible only to the customer and authorized administrators.

### 5.3 Wishlist and cart/order preparation
**FR-020:** A guest shall be able to maintain a local wishlist without creating an account.

**FR-021:** A registered customer shall be able to maintain a wishlist associated with their account.

**FR-022:** The system shall support preparing an order request from available products and selected options.

**FR-023:** The system shall validate product availability and requested quantity before accepting an order request.

**FR-024:** The system shall not oversell available stock. The exact stock reservation/release policy must be defined in the order workflow design before implementation.

### 5.4 Catalogue and inventory administration
**FR-030:** The creator shall be able to create, edit, publish, unpublish, and archive products.

**FR-031:** Product information shall include at minimum name, description, category, price configuration, availability, and images.

**FR-032:** The creator shall be able to upload multiple product images.

**FR-033:** Product image upload shall support standard browser file selection and, on compatible mobile devices, camera capture.

**FR-034:** The creator shall be able to configure product options/variants and pricing as required by the product.

**FR-035:** The system shall support quantity-based stock because some artworks may have multiple copies.

**FR-036:** Stock quantities shall be validated and adjusted through controlled inventory operations, not arbitrary customer-side input.

**FR-037:** Video upload is excluded from Phase 1.

### 5.5 Customisation
**FR-040:** A customer shall be able to submit a customisation request with the relevant product/order request.

**FR-041:** The customer shall be able to provide a written description and any supported reference attachment if the final upload policy permits it.

**FR-042:** The creator shall be able to review, accept, decline, or request clarification for a customisation request.

**FR-043:** A customisation request shall not be treated as accepted or priced until the creator confirms it.

### 5.6 Order request and seller confirmation
**FR-050:** The customer shall submit an order request with selected products/options, quantities, and delivery address.

**FR-051:** The order request shall initially be marked as awaiting seller review/quote.

**FR-052:** The creator shall review the request and confirm availability, customisation feasibility, product amount, shipping amount, and any configured applicable charges/taxes.

**FR-053:** The creator shall issue a final quote showing a clear breakdown and total payable amount.

**FR-054:** Shipping shall be paid by the customer and included in the final quote.

**FR-055:** All orders shall follow the seller-confirmation/final-quote approach because shipping may vary. Do not bypass this process for products that appear to have a fixed price.

**FR-056:** The customer shall be able to approve or reject the final quote.

**FR-057:** Payment shall not be requested as due until the customer has approved the final quote.

**FR-058:** If a quote expires or needs revision, the system shall preserve the previous quote history and record the new quote. Quote expiry policy needs owner approval before implementation.

**FR-059:** The system shall preserve order snapshots of product name, selected options, unit price, quantity, shipping, tax/charges, and final total so later catalogue edits do not rewrite historical orders.

### 5.7 Shipping
**FR-060:** The initial market shall be India.

**FR-061:** International shipping is future scope.

**FR-062:** Shipping cost shall be customer-paid and included in the final seller-confirmed quote.

**FR-063:** Shipping shall be manageable manually/configurably in Phase 1. The seller may set the shipping amount based on destination/order details.

**FR-064:** Do not invent shipping rates or claim automatic pincode/courier calculation unless a specific approved rule/provider is implemented.

**FR-065:** The system shall record shipping/fulfilment details and status as defined in the order workflow.

### 5.8 Payments
**FR-070:** Phase 1 shall support UPI QR/intent and bank transfer instructions.

**FR-071:** Payment receiving details shall be configurable by an authorized administrator.

**FR-072:** Payment instructions shall be displayed only after the customer approves the final quote.

**FR-073:** The system may collect a payment reference/transaction ID and optional screenshot/evidence, subject to security and retention rules.

**FR-074:** UPI intent launch, QR display, customer-provided reference, or screenshot shall not automatically mark an order as paid.

**FR-075:** The creator shall manually verify payment receipt and record the verification outcome.

**FR-076:** The system shall record who verified payment and when.

**FR-077:** A future payment gateway may be integrated, but gateway integration is excluded from Phase 1.

### 5.9 Order lifecycle and support
**FR-080:** Customers shall be able to view order status and relevant status history.

**FR-081:** Administrators shall be able to update order status through controlled transitions.

**FR-082:** Phase 1 shall provide a direct WhatsApp support/contact route.

**FR-083:** Automated cancellation, refund, and return workflows are later-phase scope.

**FR-084:** The system shall not display a self-service cancellation/refund/return feature unless it is implemented and supported by an approved policy.

### 5.10 Notifications
**FR-090:** The system shall provide appropriate customer notifications for key order events using the approved channels.

**FR-091:** WhatsApp notifications may be used if an approved integration/provider is available and its cost, credentials, and operational requirements are accepted.

**FR-092:** Do not assume a WhatsApp Business API account or paid messaging provider exists. A click-to-chat support link is distinct from automated notifications.

**FR-093:** Email notifications may be used where configured. Delivery failures shall not silently change order/payment state.

### 5.11 Administration and settings
**FR-100:** The administration interface shall use Django Unfold.

**FR-101:** Admin pages shall be usable on mobile for common operational tasks.

**FR-102:** Product and image management shall work from a mobile browser where supported.

**FR-103:** Authorized administrators shall be able to configure store contact details, WhatsApp number/link, payment instructions, and other approved store settings.

**FR-104:** Tax/GST invoice settings shall be configurable.

**FR-105:** Tax rates, registration details, and invoice claims shall not be hard-coded or invented. Tax configuration must be supplied and approved by the business.

**FR-106:** The system shall provide basic analytics useful to the creator, including orders, sales/payment status, popular products, stock, and time-based summaries where the underlying data supports them.

**FR-107:** No general-purpose homepage/page builder is required.

### 5.12 Future seller readiness
**FR-110:** Phase 1 shall be operated by one creator/seller.

**FR-111:** Do not expose seller onboarding, seller dashboards, commissions, settlements, or seller self-service listing approval in Phase 1.

**FR-112:** Architecture should avoid unnecessary coupling that would make a future seller ownership model impossible, but must not implement speculative multi-tenant complexity now.

## 6. Non-functional requirements
**NFR-001 Mobile usability:** Core storefront and admin workflows shall be usable on common mobile screen sizes.

**NFR-002 Performance:** Public pages should load efficiently; use pagination, optimized images, and appropriate caching only where justified.

**NFR-003 Security:** Apply Django security practices, CSRF protection, server-side authorization, secure password handling, input validation, and safe upload handling.

**NFR-004 Privacy:** Protect customer contact details, addresses, order records, and payment evidence.

**NFR-005 Reliability:** Order totals and payment state must be consistent and auditable.

**NFR-006 Maintainability:** Use a modular Django codebase with clear app boundaries and tests.

**NFR-007 Accessibility:** Use semantic HTML, labels, keyboard-accessible controls, and adequate contrast.

**NFR-008 Portability:** Avoid unnecessary hosting-provider lock-in while the hosting choice is undecided.

**NFR-009 Auditability:** Record sensitive administrative actions affecting prices, stock, quotes, payment status, and tax settings.

**NFR-010 Data integrity:** Preserve historical order snapshots and prevent invalid stock/payment/order transitions.

## 7. Business rules
1. An order request is not a confirmed sale.
2. The seller must confirm the final amount for every order.
3. The final amount includes shipping and any approved applicable charges.
4. Customer approval is required before payment becomes due.
5. Payment is pending until the seller verifies receipt.
6. Payment evidence submitted by a customer is not equivalent to verified payment.
7. Customer pays shipping.
8. Guest wishlist does not grant guest checkout.
9. Customisation is subject to seller review.
10. Stock must not be oversold.
11. Historical order details must remain stable after product edits.
12. No tax rate or legal status may be assumed by the application.

## 8. Acceptance criteria for the end-to-end happy path
1. Guest browses a published product and can add it to a local wishlist.
2. Guest attempts to place an order and is directed to register/sign in.
3. Registered customer selects product/options/quantity and a delivery address.
4. Customer submits an order request and optional customisation request.
5. Creator reviews the request and creates a final quote including shipping.
6. Customer sees the quote breakdown and approves it.
7. Payment instructions are displayed.
8. Customer makes payment externally and submits reference/evidence if the feature is enabled.
9. Creator independently verifies receipt and marks payment verified.
10. Creator fulfils the order and updates status.
11. Customer sees status and can contact support through WhatsApp.

## 9. Assumptions and unresolved details
- Exact catalogue/product taxonomy is to be confirmed from the original questionnaire/SRS.
- Exact meanings of some earlier multiple-choice answers (recorded as Q1=a,b,c and Q6=D) are not recoverable from the current decision summary. They must not be guessed.
- Database and media storage: SQLite and local-folder media storage are approved for the initial phase (see `11-DECISION-LOG.md`, D-021 and D-022).
- Hosting provider and deployment topology are undecided.
- Exact shipping calculation rules are not defined; manual seller quote is the Phase 1 baseline.
- Exact email provider, WhatsApp integration method, and notification templates are not finalized.
- Tax/GST treatment and invoice wording require business-provided configuration and appropriate review.
- Quote expiry, stock reservation timing, and quote revision rules require workflow-level decisions before implementation.
