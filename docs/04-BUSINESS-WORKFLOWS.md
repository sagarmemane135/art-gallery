# 04. Business Workflows

## 1. Customer registration
1. Visitor selects register.
2. System accepts email/password and validates email format.
3. Disposable/temporary email validation runs.
4. Customer verifies email if email delivery is configured and required by the approved security design.
5. Customer signs in and manages profile/addresses.

Do not claim disposable-email detection is perfect. Keep validation logic replaceable and document the chosen source/list and failure behaviour.

## 2. Guest wishlist
1. Guest browses products.
2. Guest adds/removes items from a browser-local wishlist.
3. Wishlist is not a purchase or stock reservation.
4. If the guest registers, wishlist migration/merge behaviour must be decided before implementation. Do not silently promise automatic merge.

## 3. Product administration
1. Creator creates a draft product.
2. Creator adds description, category, pricing, options/variants, stock quantity, and images.
3. Creator previews the product.
4. Creator publishes it.
5. Creator can unpublish/archive it later.
6. Historical orders retain their snapshots.

## 4. Customisation request
1. Customer selects a product and enters customisation details.
2. Request is attached to an order request.
3. Creator reviews feasibility.
4. Creator accepts, declines, or asks for clarification.
5. Any price or delivery impact is reflected in the final quote.
6. Customer sees the final quote before payment.

## 5. Order request and quote
1. Registered customer selects products/options/quantities and delivery address.
2. Server revalidates product publication status, options, and stock.
3. Customer submits an order request.
4. Order enters `submitted_pending_review`.
5. Creator reviews details and customisation.
6. Creator confirms item prices, shipping, and approved tax/charges.
7. System creates an immutable quote version and notifies customer through configured channels.
8. Customer approves or rejects the quote.
9. If rejected, order is closed or returned for discussion according to the approved status policy.
10. If revised, create a new quote version; do not overwrite the old version.

## 6. Payment
1. Customer approves the active quote.
2. System displays configured UPI QR/intent and/or bank transfer instructions.
3. Customer pays externally.
4. Customer may submit transaction reference/evidence.
5. Payment remains pending.
6. Creator checks actual receipt through their banking/UPI channel.
7. Creator marks payment verified or rejected and records an internal note.
8. Order moves to the next permitted status only after verification.

## 7. Fulfilment and shipping
1. Creator prepares the order after payment verification, unless an explicitly approved exception exists.
2. Creator records fulfilment/shipping details.
3. Creator updates order status.
4. Customer can view the latest status and contact support.
5. International fulfilment is not supported in Phase 1.

## 8. Suggested order state model
Proposed names for review:
- `submitted_pending_review`
- `awaiting_customer_quote_decision`
- `quote_rejected`
- `awaiting_payment`
- `payment_under_review`
- `payment_verified`
- `processing`
- `shipped`
- `delivered`
- `closed`

Do not add cancellation/refund/return states as customer-facing flows until their policies and implementation are approved. Administrative correction paths must be audited.

## 9. Stock policy decision required
Before coding inventory/order submission, decide:
- Is stock reduced when the customer submits a request, when seller issues a quote, when customer approves, or only after payment verification?
- How long can stock be reserved?
- What happens when two customers request the last available copy?
- How are rejected/expired quotes released?

The system must prevent overselling even before the exact reservation policy is finalized.
