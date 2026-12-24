# Phase 3 employee profiles

21 December 2026 | ASMEP-EMP-032 | Group 1

## Implemented locally

HRMS migration 0010 follows 0009. It extends the existing employee table with middle_name,
official_phone, grade_id, employment_type_id, employee_status_id, confirmation_date,
notice_period_days and contract_end_date. First and last names expand to 100 characters.
The ORM field employment_type_master maps to employment_type_id because employment_type
remains a legacy choice. The migration preserves employee codes, UUIDs and old contact fields.
No automatic classification or data backfill is included.

| Batch | Tables or changes |
| --- | --- |
| 3A | Employee fields and master link validation in employee_service |
| 3B | employee_personal_details, employee_address, employee_emergency_contact |
| 3C | employee_family_details, employee_nominee |
| 3D | employee_qualification, employee_training, employee_experience |
| 3E | employee_skill, language_master, employee_language |

Use profile_service.save_section for HR section writes after checking the active assignment
and operation permission at the API boundary. Pass resolved objects and an existing row_id
for updates. The service checks tenant, employee ownership, linked documents and active references.
Audit changes contain field names and redaction markers. Profile endpoints and self-service
write permissions are pending. Existing EmployeeSerializer excludes the new fields.
The employee full name includes a middle name when available.

## Owner setup and review

- Install backend requirements before enabling nominations. Set HRMS_NOMINEE_KEY through
  the backend secret environment to a dedicated Fernet key. Keep it stable across restarts
  and workers. Plan secure backup and rotation before storing real nominations.
  Never store it in code, imports, audit logs or tickets.
- Without the key or cryptography the service refuses nominee writes. The encrypted nominee test passed with cryptography 51.0.1 and an ephemeral test key.
- Validate migration 0010 on a reviewed staging copy before rollout. Review legacy addresses,
  contact numbers, grades, employee codes, termination dates and active employee status.
  Confirm mappings for full time, part time, active and confirmed with HR.
  An explicit legacy status or type change clears the corresponding stale link if no
  replacement is supplied. Offboarding clears the status link. Reconcile before cutover.
- Nominee allocations use inclusive dates and allow partial drafts up to 100 percent per scheme.
  Final verification and approval rules remain pending. Language catalogue data needs HR review.

## Next batches

- 3F and 3G cover bank, statutory and document protection. Rename hrms_bankdetail to
  employee_bankdetail in a new migration and preserve IDs and columns. Support multiple
  accounts with one active primary salary account. Plan encryption before sensitive imports.
- 3H and 3I add references, separate employee_other_information and versioned employee_declaration,
  project allocation, employment and status history. Restrict sensitive declarations.
- 3J through 3L cover scoped APIs, UI, verification, login and profile workflow metadata.
  Keep recruitment offers and recruitment onboarding in Phase 4.
- 3M uses tenant plus employee code and stable per-section source_ref for repeating rows.
  Preserve leading zeros. Validate masters, resolve managers in a second pass and confirm before
  saving. Track batches, errors and row references without copying sensitive values into logs.
  Do not activate logins or accept declarations from Excel. Add source and batch metadata here.
- 3N covers end-to-end access, import, security and rollout checks.

## Group 2 | ASMEP-EMP-033 | 21 December 2026

The following local implementation supersedes the earlier 3F through 3I planning notes.

| Batch | Implemented |
| --- | --- |
| 3F | BankDetail table rename and multiple accounts, restricted employee_statutory_details |
| 3G | EmployeeDocument metadata, file hash, type and version support, verification actor and time |
| 3H | employee_reference, employee_other_information and separate employee_declaration |
| 3I | employee_project_assignment, employee_employment_history and employee_status_history |

Use the HRMS employee_records service for bank and statutory writes, verification, upload
and employee acceptance. Use profile_service for references, other information and assignments.
Resolve the active role and enforce action rights before calling services from new APIs.
Existing bank POST promotes the submitted account, keeps the earlier account as secondary
and matches an existing number within the employee. The active primary is unique.
New private attributes are excluded from the legacy serializers. The HR bank read retains
its prior full value contract. Self-service returns a masked value. The legacy document
upload accepts its old categories. Typed uploads use the service until 3J exposes them.
Medical and conviction collection remains disabled. No Aadhaar number storage was added.
The declaration service requires explicit employee acceptance and an owned signature file.
It only creates new versions. Supply approved text from the server in 3J.
Assignments validate project scope via the PMG interface. Overlapping allocations may total
at most 100 percent. Changes through employee create, update and offboarding services record
history from rollout onward. No historical transfers were guessed.

### Owner rollout

1. Use a verified backup and a staging rehearsal. Pause writes and stop older workers during
   the rename. The old application expects hrms_bankdetail and a single bank account.
2. Provide a dedicated stable Fernet key as HRMS_PRIVATE_KEY via the secret environment
   for migrations and every application worker. Keep HRMS_NOMINEE_KEY separate. Generate
   the key once, store it securely and retain it for recovery. Never log it or commit it.
   The project does not automatically copy these keys from Django settings into os.environ.
3. Review the migration plan and apply through HRMS 0012 together. 0011 renames the bank
   table to employee_bankdetail. 0012 protects legacy numbers across all tenants, verifies
   the encrypted round trip, stores the last four digits and clears the legacy plaintext
   value while keeping the column. It marks the prior account primary and maps verified
   documents without inventing an actor. Missing key with legacy accounts stops 0012.
   Supply the correct key and retry before resuming traffic. The migration has no automatic
   reverse. Recovery requires the matching application version, verified backup and key.
4. Verify counts, account ownership, masked reads, primary flags and authorized verification
   in staging. Review old file metadata and missing historical assignments separately.
   Imported rows must use these same services. APIs, screens, RBAC integration and Excel
   import remain in 3J through 3N.

## Group 3 | ASMEP-EMP-034 | 21 December 2026

The owner reported 0011 and 0012 applied. Migration 0013 adds profile review fields.
Existing employee profiles start active. Profile state is separate from employment status.
New directory API creates start in draft. Historical records are not backfilled with invented
review events. No recruitment offer, invitation email or automatic password generation is included.

### Owner rollout and manual test

1. Confirm the environment has both protected field keys, HRMS_PRIVATE_KEY and HRMS_NOMINEE_KEY.
   Never rotate either key by simply replacing it. Test on a reviewed staging copy.
2. From backend review `python manage.py migrate hrms 0013 --plan` before running
   `python manage.py migrate hrms 0013`. Deploy matching API and frontend builds.
3. For the optional language catalogue run
   `python manage.py seed_hr_masters --tenant TENANT_UUID --master languages --dry-run`.
   Review conflicts before repeating without --dry-run. This explicit option adds English,
   Hindi, Marathi, Gujarati, Tamil and Telugu. Default seed selections are unchanged.
4. Sign in as an authorized HR administrator. Open HRMS > Employee Management > Employee Master.
   Check filters and actions. Add an employee, save a draft, then edit Employment.
   Assign an active branch, department, designation and grade in the employee company.
   Submit, send back with a correction note, edit and resubmit. An authorized reviewer
   approves and activates. The actor cannot approve their own profile. Submitted and
   approved profiles are locked for profile edits. Use return for corrections.
5. Verify new drafts do not receive automatic leave balances or account links before
   activation. Payroll generation selects active profiles. Activation allocates leave and
   allows separate administrator login creation with the existing employee role assignment.
   Use Global for additional scoped roles. Check self-service under My Profile > Profile details
   with a linked employee account. A new hire without a login needs HR to enter draft details.
6. Verify masked bank responses, declaration signature ownership, employment history and document
   permissions on staging. Review version 1 declaration wording with HR before use.
   No medical or conviction collection is enabled.

### API and access

Use GET and POST /api/v1/hrms/employee-profiles/{employee UUID}/{section}/.
GET returns visible section names, field metadata, permitted actions, workflow transitions
and rows. POST uses operation, optional row_id and values. Use add, edit, delete (deactivate)
and verify for applicable rows. File uploads use multipart with operation=add and flat fields.
On overview use submit, return (with note), approve and activate. The existing Employees API
remains the directory and create route. The new fields are edited through overview.

HR operations use employee-master actions and document-verification for documents.
Self-service is limited to the linked employee and permitted personal sections.
Staff cannot submit a declaration on behalf of another employee. A self-service signature
requires a SIGNATURE document type. History exposes change field names rather than audit payloads.
The personal and statutory one-to-one records are edited in place. New declarations are versioned.
The project picker depends on project list access. Server-side scope checks remain mandatory.

### Verification

Ruff, Django system checks, HRMS migration comparison, 116 isolated HRMS tests, feature and
web TypeScript, Vite build and offline Chrome checks passed. Browser mocks covered listing,
actions, editing, save feedback, draft form and a 390px edit view. The OpenAPI contract validated
with two status enum naming warnings. No live UAT or production migration was run by the agent.
Group 4 covers Excel imports, legacy reconciliation and final validation.

## Group 4 | Employee Excel import | 24 December 2026

ASMEP-EMP-041 through 044 implemented the local 3M workbook, preview, execution
and history workflow. See the [import guide](HRMS-EMPLOYEE-IMPORT.md) for fields,
mode selection, recovery and owner UI results. The owner verified creation,
updates, mixed upsert, rejection and cancellation. Import table styling was revised
after the walkthrough. Visual review is deferred.

Before rollout, verify HRMS 0014 and its prerequisites in the target environment.
Keep legacy reconciliation, complete regression and 3N staging checks open.
