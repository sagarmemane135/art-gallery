# Django Standards

- Follow current stable Django conventions and official documentation.
- Use Django ORM for normal persistence; avoid raw SQL unless justified and reviewed.
- Use migrations for schema changes and inspect generated migrations.
- Use forms/model forms or equivalent server-side validation.
- Use named URLs and reverse resolution.
- Keep views thin; put reusable business operations in service/domain modules.
- Use transactions for quote creation, stock movements, and other multi-record business operations.
- Use Decimal for currency.
- Add tests for permissions, invalid input, and business state transitions.
- Avoid premature abstraction and unnecessary dependencies.
