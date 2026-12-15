# 08. Deployment

## 1. Status
Hosting provider is undecided. This document defines provider-neutral requirements, not a selected production topology.

## 2. Environments
- Local development
- Test/CI
- Staging (recommended before public launch)
- Production

Use separate environment variables and credentials per environment. Never copy production secrets into development.

## 3. Production components
Expected capabilities:
- Supported Python runtime
- Django application server
- SQLite initially (D-021; ensure persistent disk and backups; PostgreSQL optional later)
- Local folder media storage initially (D-022; must reside on persistent storage, not ephemeral container filesystem)
- HTTPS/TLS
- Static asset serving
- Scheduled backups
- Centralized logs and error monitoring

Specific vendors and instance sizes must be selected after comparing cost, region, backup, maintenance, and operational effort.

## 4. Configuration
Use environment variables for:
- Django secret key
- Debug flag
- Allowed hosts
- Database connection
- Email configuration
- Media storage configuration
- WhatsApp integration credentials, if approved
- Any external integration secrets

Do not commit `.env` files containing real secrets.

## 5. Database and media
- Run migrations through a controlled release process.
- Back up database and uploaded media.
- Test restore procedures, not merely backup creation.
- Define retention and access control for media.
- Do not use ephemeral container filesystem for production uploads.

## 6. Release process
1. Run automated tests.
2. Review migration plan.
3. Deploy to staging.
4. Smoke-test registration, catalogue, order quote, and payment-verification flows.
5. Obtain release approval.
6. Deploy production.
7. Verify health and logs.
8. Have a rollback plan.

## 7. Still to decide
- Hosting provider and region
- Email provider
- Domain and DNS
- Backup retention and recovery objectives
- Monitoring/error reporting
- Deployment automation
