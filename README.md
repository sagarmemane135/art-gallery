# Art Gallery

Documentation-first Django e-commerce project for a creator-led art gallery.

## Current stage
Milestone **M12** (Failure-isolated transactional email notifications for key order lifecycle events, masked `NotificationLog` audit table, WhatsApp click-to-chat & order-specific support links, and WhatsApp automation adapter stub) is implemented and ready for owner acceptance before final **M13** QA & security readiness.

## Local setup
1. Create and activate the virtual environment (Python 3.12+):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and adjust values for local development.
3. Run migrations and baseline tests:
   ```powershell
   python src\manage.py migrate
   python src\manage.py test tests -t .
   ```
4. Start the development server:
   ```powershell
   python src\manage.py runserver
   ```
   - Storefront placeholder: `http://127.0.0.1:8000/`
   - Health check: `http://127.0.0.1:8000/health/`
   - Django Unfold admin: `http://127.0.0.1:8000/admin/`

## Key documents
- `AGENTS.md`: persistent instructions for AI coding agents.
- `docs/01-SRS.md`: business and functional requirements.
- `docs/02-ARCHITECTURE.md`: proposed technical structure and architecture decisions.
- `docs/11-DECISION-LOG.md`: approved decisions, recommendations, and unresolved questions.
- `docs/12-REQUIREMENTS-TRACEABILITY.md`: requirement-to-code/test mapping.
- `.agents/rules/`: focused engineering rules.
- `.agents/workflows/`: repeatable development workflows.

## Working method
1. Read the documentation before changing code.
2. Work on one approved milestone at a time.
3. Plan, implement, test, document, review.
4. Commit a Git checkpoint after each accepted milestone.
5. Never silently change business rules or architecture.

## Initial product scope
One creator/seller, India-first, customer registration before purchase, customer customisation requests, seller-confirmed final order amount including shipping, and manually verified UPI/bank-transfer payments. See the SRS for details and exclusions.
