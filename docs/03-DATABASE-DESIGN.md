# 03. Database Design

## 1. Design principles
- Store money in decimal fields, never floating point.
- Preserve historical snapshots for orders and quotes.
- Use explicit status fields/choices and controlled transitions.
- Keep customer-owned data protected by server-side authorization.
- Do not model speculative marketplace features in Phase 1.
- Add indexes based on real query patterns and test data.

## 2. Proposed entities
The following is a conceptual starting point, not a finalized schema. Field names and cardinalities must be reviewed before migrations.

### Accounts
**User**
- id
- email (unique, normalized)
- password hash (managed by Django)
- is_active
- date_joined

**CustomerProfile**
- user (one-to-one)
- display_name
- contact_number (optional if business confirms it is needed)
- created_at / updated_at

**CustomerAddress**
- customer
- recipient_name
- address_line_1 / address_line_2
- city
- state
- postal_code
- country (default India for Phase 1)
- landmark (optional)
- is_default
- created_at / updated_at

### Catalogue
**Category**
- name
- slug
- description
- is_active
- display_order

**Product**
- category
- name
- slug
- description
- publication_status
- base_price (if applicable)
- created_at / updated_at

**ProductOption / ProductVariant**
- product
- creator-defined option label/value
- price adjustment or explicit price
- SKU/reference (optional)
- is_active

**ProductImage**
- product
- image file
- alt_text
- display_order
- is_primary

### Inventory
**InventoryItem**
- product or variant reference
- available_quantity
- reserved_quantity (only if reservation policy is approved)
- updated_at

**StockMovement**
- inventory item
- movement type
- quantity delta
- reason
- related order (optional)
- created_by
- created_at

### Orders
**Order**
- customer
- order_reference
- status
- delivery address snapshot
- currency (INR initially)
- subtotal snapshot
- shipping amount
- tax/other charge snapshot
- grand total
- customer quote decision
- created_at / updated_at

**OrderItem**
- order
- product reference (nullable if product later archived/deleted under retention policy)
- product name snapshot
- selected option snapshot
- unit price snapshot
- quantity
- line total snapshot

**CustomisationRequest**
- order
- customer description
- status (submitted, needs_clarification, accepted, declined)
- creator response
- timestamps

**OrderQuote**
- order
- version
- item subtotal
- shipping amount
- tax/charges amount
- total
- notes
- created_by
- created_at
- customer decision and decision timestamp

**OrderStatusHistory**
- order
- old status
- new status
- note
- changed_by
- created_at

### Payments
**PaymentInstruction**
- method (UPI / bank_transfer)
- display name
- UPI ID or bank details as applicable
- QR image or generated QR source (implementation decision)
- instructions
- is_active

**PaymentSubmission**
- order
- quote version
- method
- transaction/reference number
- optional evidence file
- submitted_at

**PaymentVerification**
- payment submission
- status (pending, verified, rejected)
- verified_by
- verified_at
- internal note

### Settings and analytics
**StoreSettings**
- store name and contact details
- WhatsApp support number/link
- payment instruction configuration
- invoice/tax configuration fields
- operational settings

Settings that need audit history should not be stored only as opaque JSON.

## 3. Important data rules
- Email is normalized before uniqueness checks.
- A customer can own multiple addresses.
- An order stores a delivery-address snapshot so later address edits do not alter past orders.
- An order item stores product name, option, price, and quantity snapshots.
- Each quote version is immutable once issued; revisions create a new version.
- A customer can approve only the currently active quote.
- Payment submissions reference the quote they intend to pay.
- Only authorized administrators can verify payment.
- Payment status and order status must not be conflated.
- Stock adjustment must be transactional and auditable.
- Do not delete historical orders/payments as a side effect of deleting a product or customer account.

## 4. Conceptual ER diagram
```mermaid
erDiagram
    USER ||--o| CUSTOMER_PROFILE : has
    CUSTOMER_PROFILE ||--o{ CUSTOMER_ADDRESS : saves
    CATEGORY ||--o{ PRODUCT : contains
    PRODUCT ||--o{ PRODUCT_IMAGE : has
    PRODUCT ||--o{ PRODUCT_VARIANT : offers
    PRODUCT ||--o| INVENTORY_ITEM : tracks
    PRODUCT_VARIANT ||--o| INVENTORY_ITEM : tracks
    CUSTOMER_PROFILE ||--o{ ORDER : places
    ORDER ||--|{ ORDER_ITEM : contains
    ORDER ||--o{ ORDER_QUOTE : receives
    ORDER ||--o{ ORDER_STATUS_HISTORY : records
    ORDER ||--o| CUSTOMISATION_REQUEST : may_have
    ORDER ||--o{ PAYMENT_SUBMISSION : has
    PAYMENT_SUBMISSION ||--o{ PAYMENT_VERIFICATION : reviewed_by
```

## 5. Before implementation
The owner and agent must approve:
- Exact product/variant model and whether stock belongs to product, variant, or both.
- Whether customisation attachments are required.
- Stock reservation timing and release rules.
- Quote expiry and revision rules.
- Whether payment verification needs one or multiple review records.
- Tax/invoice fields based on business-provided requirements.
- Database engine and media storage.
