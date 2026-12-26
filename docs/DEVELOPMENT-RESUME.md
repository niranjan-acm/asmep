# Resume ASMEP on another machine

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

**ASMEP-REC-007A-2** covers employee models, document storage and onboarding gap analysis.
Begin with a read-only plan. Map Candidate, Applicant, offer documents, employee profile,
family, dependants, KYC, bank, experience and existing approval models. Check restricted
access and current hire preconditions before changing code. Review the private source
`docs/sources/business-documents/main_form-11-declaration-form-india.pdf` alongside
Form 2. Check the applicable official forms before implementing statutory workflows.

The current service requires signed acceptance and completed checks before hire.
The owner approved moving final verification after document submission. This change
remains pending. Design restricted pre-onboarding after signed acceptance. Preserve
identity, vacancy capacity, tenant isolation, audit, draft status and existing activation gates.
Avoid payroll, attendance and normal employee access until activation.

## Verification state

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
Resume ASMEP-REC-007A-2. Propose a read-only review of the handoff, project memory,
employee models, document storage, Form 11 and pre-onboarding gaps. Wait for my GO.
```
