# Workflow: Test Feature

1. Read the requirement and acceptance criteria.
2. Identify positive, negative, permission, boundary, and concurrency cases.
3. Add or update unit and integration tests.
4. Run focused tests first, then the relevant broader suite.
5. Report exact commands and pass/fail counts.
6. Do not hide, skip, or weaken failing tests merely to get a green result.
7. For any UI change, start the dev server and verify mobile (~375px) and desktop (~1280px) responsiveness in the browser, fixing layout issues before completion.
8. Update traceability with the actual test references.
