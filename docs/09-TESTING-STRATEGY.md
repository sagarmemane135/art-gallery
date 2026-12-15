# 09. Testing Strategy

## 1. Principles
Test business rules and state transitions, not only whether pages render. Every requirement should map to one or more tests.

## 2. Test levels
### Unit tests
- Price and quote calculations
- Shipping inclusion
- Tax configuration handling
- Stock validation and movements
- Quote versioning
- Order state transitions
- Disposable-email validation behaviour
- Permission/service rules

### Integration tests
- Registration and login
- Address ownership
- Product and variant administration
- Order request creation
- Seller quote creation
- Customer quote approval/rejection
- Payment submission and manual verification
- Order status updates
- Admin settings permissions

### Browser / end-to-end tests
- Guest browse and local wishlist
- Guest checkout restriction
- Customer registration and order request
- Seller quote and customer approval
- Payment instructions and manual verification
- Mobile product image upload
- Mobile order review/admin operations

## 3. Critical negative tests
- Customer cannot view another customer's order/address.
- Customer cannot change the final total from browser input.
- Customer cannot mark their own payment verified.
- Screenshot upload cannot mark payment as verified.
- Payment cannot become due before quote approval.
- Unpublished product cannot be newly ordered.
- Stock cannot be oversold under concurrent requests.
- Product edits do not change historical order snapshots.
- Unauthorized user cannot change payment/tax settings.
- Invalid or oversized upload is rejected safely.

## 4. Test data
Use synthetic data only. Never copy real customer addresses, payment references, or credentials into fixtures.

## 5. Definition of test completion
- Relevant tests pass in CI/local environment.
- New business rule has both positive and negative tests.
- Migration tests and data integrity checks pass where relevant.
- Browser smoke tests cover changed critical paths.
- Known untested areas are reported explicitly.
