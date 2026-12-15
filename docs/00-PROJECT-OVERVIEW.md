# 00. Project Overview

## 1. Product vision
Create a polished, mobile-friendly online art gallery where customers can discover artworks, request customisations, receive a seller-confirmed final price including shipping, and pay using supported Indian payment methods.

The first release is a creator-operated store, not a full marketplace. The architecture should avoid blocking a future transition to multiple sellers, but Phase 1 must remain simple to operate.

## 2. Business model
- One creator/seller operates the store initially.
- The creator manages products, images, variants, inventory, pricing, orders, payment verification, shipping details, and store settings.
- Customers register before placing an order.
- Customers may browse and maintain a local wishlist without registering.
- Customers can request customisation. The seller reviews the request and confirms whether it can be fulfilled.
- Seller confirms the final amount, including shipping, for every order.
- Customer approves the final amount before proceeding to payment.
- Phase 1 payment methods: UPI QR/intent and bank transfer.
- Seller manually verifies receipt of funds.

## 3. Target users
### Customer
Discovers products, views details and images, creates an account, saves addresses, adds items to a wishlist/cart or order request, submits customisation details, reviews the seller-confirmed amount, pays, and tracks order status.

### Creator / administrator
Uses Django Unfold admin to manage catalogue, stock, customer requests, order quotes, payment verification, fulfilment, store settings, and basic business analytics.

### Future seller
Not an active Phase 1 role. Future multi-seller support may introduce seller-specific catalogue and operational permissions after a separate business and security design.

## 4. Product principles
- Mobile-first customer experience and mobile-usable administration.
- Clear pricing and order status; no hidden shipping charge.
- Human confirmation where price, customisation, or shipping is uncertain.
- No false payment-success claims.
- Keep the first release operationally manageable.
- Build a maintainable Django modular monolith.
- Make important business settings configurable without building a generic page builder.

## 5. Phase 1 success criteria
- Creator can add/edit/archive products and upload multiple images from desktop or phone.
- Product pricing, variants/options, and stock quantities can be managed.
- Customer can register with email/password and save multiple addresses.
- Guest wishlist can be maintained locally; purchase requires registration.
- Customer can submit an order/customisation request.
- Seller can review the request and confirm the final amount including shipping.
- Customer can approve or reject the confirmed amount.
- Seller can record and manually verify UPI/bank transfer payments.
- Customer can see meaningful order status updates.
- Customer can contact the creator through WhatsApp for support.
- Creator can view useful basic analytics.
- Tax/invoice settings can be configured, without hard-coded tax assumptions.
- Core flows work on mobile.

## 6. Out of scope for Phase 1
- Full multi-vendor marketplace and seller onboarding.
- Seller commissions, payouts, or settlements.
- Automated payment gateway integration.
- Automated bank/UPI payment reconciliation.
- Automated cancellation/refund/return workflows.
- Courier aggregator or live carrier-rate API unless separately approved.
- International shipping.
- Product video uploads.
- Homepage/page builder.
- Customer-facing ERP-style portal.
- Complex loyalty, subscription, or marketing automation.

## 7. Known decisions and unresolved items
See `11-DECISION-LOG.md`. In particular, hosting provider is undecided. SQLite and local-folder media storage are approved for the initial phase (D-021, D-022). Some earlier questionnaire answers were recorded as letter choices without their full question text; do not infer their meaning.
