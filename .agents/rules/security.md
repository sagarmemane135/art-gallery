# Security Rules

- Never commit secrets or real customer/payment data.
- Enforce object ownership and role permissions server-side.
- Keep CSRF enabled for state-changing operations.
- Validate uploads by content, size, dimensions, and approved formats.
- Do not trust browser totals, payment claims, screenshots, or client-side validation.
- Only an authorized administrator can verify payment.
- Do not expose customer addresses, order data, payment evidence, or internal notes to other customers.
- Use secure production settings and HTTPS.
- Audit sensitive changes to price, stock, quote, payment, tax, and order status.
