# 05. UI/UX Guidelines

## 1. Visual direction
- Modern, handmade-art marketplace feel, while clearly communicating that Phase 1 is one creator's gallery.
- Light green and white visual theme.
- Calm, premium, uncluttered presentation that lets artwork lead.
- Avoid generic dashboard clutter and excessive gradients/animations.
- Use consistent spacing, typography, button styles, form patterns, and status labels.

## 2. Responsive approach
- Mobile-first layouts.
- Test narrow mobile widths, common Android/iOS browsers, tablet, and desktop.
- Product cards should adapt without cropping important artwork.
- Forms should be comfortable to complete on a phone.
- Admin tasks such as adding products, uploading images, reviewing orders, and changing statuses must be usable on mobile.

## 3. Storefront
- Clear navigation to catalogue/categories and support.
- Product images should be prominent, optimized, and have useful alt text.
- Product details should clearly show price/variant information and stock/availability.
- Explain that final shipping and total are confirmed by the seller before payment.
- Customisation must be presented as a request subject to creator approval.
- Avoid implying instant checkout or instant payment confirmation.

## 4. Order and quote presentation
Show a transparent breakdown:
- Items and quantities
- Product/variant details
- Item subtotal
- Shipping charge
- Applicable configured tax/charges, if any
- Final total
- Quote version/date
- Approve and reject actions

The customer should understand that approval confirms the quoted amount, while payment remains a separate step.

## 5. Payment UI
- Show only active configured payment methods.
- Clearly identify recipient/payment details.
- Provide a clear instruction that payment must be independently verified.
- Never show a success state solely because the user opened a UPI app or uploaded a screenshot.
- Do not expose internal verification notes to customers.

## 6. Admin UI
Use Django Unfold. Organize navigation around creator tasks:
- Catalogue
- Inventory
- Orders and quote review
- Payment verification
- Customers
- Store settings
- Analytics

Use clear status filters, search, and actionable list views. Avoid putting every field on one long form.

## 7. Accessibility and content
- Use semantic headings and labels.
- Provide keyboard focus states.
- Do not rely on colour alone to communicate status.
- Provide meaningful validation errors near the relevant field.
- Use readable contrast and sufficiently large touch targets.
- Keep language simple and direct.
