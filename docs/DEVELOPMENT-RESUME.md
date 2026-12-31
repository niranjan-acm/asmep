# Resume ASMEP on another machine

OPS-003 provides [standalone recovery](BACKUP-RESTORE.md#standalone-restore).
Carry the new restore script separately for older archives. The owner reported a verified
OPS-002 archive containing 582 files including 2 local media files. Confirm the restored
environment, migrations and protected records before resuming normal use.
The HRMS checkpoint is REC-009A-2. Resume at ASMEP-REC-009B.

OPS-002 targets the native SQLite installation. Before transfer use `make backup` and
follow [the full backup procedure](BACKUP-RESTORE.md#one-command-sqlite-backup).
Verify and restore into an empty project, including the private docs, database, local
uploads and .env files. Keep the passphrase separate. A live restore remains unverified.

Start with [backup and restore](BACKUP-RESTORE.md) and [Linux setup](INSTALLATION.md).
Use the project root containing AGENTS.md. Review the root and applicable service rules,
[project memory](memory/README.md), the latest [worklog](memory/WORKLOG.md) and
[recruitment tracker](HRMS-RECRUITMENT-TRACKER.md) under owner-approved scope.
No previous approval carries over to a new task. The owner handles source control and databases.

## Next development task

Design employee information rules for the restricted portal in REC-009B. Review
candidate data reuse, required and conditional fields, draft saves, progress and
field permissions. The 16 My Onboarding entries remain disabled. Plan one EPF Form
covering Form 11 and Form 2, and a separate ESIC Form in REC-011.

## Verification state

The owner showed a reserved draft case and the restricted dashboard.

Follow the [REC-008 owner checks](HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-008).
Verify migration 0023, local preview, restricted login, portal isolation, schema and
revocation on the target machine. Keep the earlier REC-007 regression checks.
Migration 0022 claims prior employee codes. Confirm the AS prefix and next number before
starting a real case. Confirm role grants, UI and API schema after rollout. No regular
employee login is available for pending cases. REC-008 adds a restricted invitation
with seven-day expiry, resend and revocation on release. Keep final verification after
evidence submission. Review the applicable form versions before REC-011.

### Earlier verification

- Employee import was exercised in create, update, upsert, invalid and cancellation flows.
- Recruitment masters, vacancies, manual candidate entry, resume suggestions without OCR,
  interviews, selection, the three CTC modes and versioned offers have local implementations.
- The owner confirmed CTC finalization and showed an accepted revised offer with signed
  evidence and completed checks. Confirm migration 0021, API schema/client, full offer
  tests, branding and PDF layout on the restored environment.
- Defer private offer storage migration. Preserve database blobs until a separate,
  verified migration. The offer settings master and UI improvements remain proposals.
- OPS-001 added setup and handoff tools. Run an isolated installation and restore drill.
  A real backup, deployment and data verification remain owner work.

Suggested next conversation message:

```text
Resume ASMEP-REC-009B employee information business rules and technical design.
Propose the next scope and wait for my GO.
```
