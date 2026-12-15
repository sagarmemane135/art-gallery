# 10. Implementation Roadmap

Milestones are sequential approval gates. The owner approves each milestone before implementation begins.

| Milestone | Scope | Exit criteria |
|---|---|---|
| M0 | SRS review, ambiguity resolution, architecture and UX approval | Owner signs off scope, decisions, data model, and first release plan |
| M1 | Django foundation, configuration, Unfold, database setup | App starts; admin works; environment configuration and baseline tests pass |
| M2 | Customer accounts, registration, login, addresses | Email/password account flow and multiple addresses work securely |
| M3 | Categories, products, options/variants | Creator can manage and publish catalogue |
| M4 | Images and inventory | Mobile-compatible image upload and safe stock management |
| M5 | Storefront and product discovery | Responsive public catalogue and product pages |
| M6 | Wishlist and order preparation | Guest local wishlist; registered customer order preparation |
| M7 | Customisation requests | Customer submits request; creator reviews and responds |
| M8 | Orders and quote lifecycle | Seller creates versioned final quote; customer approves/rejects |
| M9 | Shipping and payments | Shipping included in quote; UPI/bank instructions; manual verification |
| M10 | Invoice/tax configuration | Configurable invoice output based on owner-approved tax details |
| M11 | Analytics and store settings | Basic operational analytics and configurable settings |
| M12 | Notifications and WhatsApp support | Approved email/WhatsApp paths work or limitations documented |
| M13 | Security, end-to-end QA, deployment | Production readiness checklist passed and launch approved |

## Milestone rules
- One milestone per implementation task.
- Do not start the next milestone until exit criteria are met and owner accepts the result.
- Each milestone ends with tests, documentation updates, review, and Git commit.
- Any scope change requires an entry in the decision log and traceability matrix.
