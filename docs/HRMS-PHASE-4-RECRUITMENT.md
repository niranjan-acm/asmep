# Phase 4 | Recruitment and onboarding

ASMEP-REC-001D · 24 December 2026 · Planning baseline

Use the [delivery tracker](HRMS-RECRUITMENT-TRACKER.md) for implementation status.
This document records decisions and proposals. It does not authorize deployment or data changes.

## Confirmed decisions

- Authorized HR creates vacancies manually. There is no manpower requisition or vacancy approval step.
  This supersedes the vacancy approval assumption in D05 and the approval fields in the database crosswalk.
  Approval of compensation and offer release remains a separate decision.
- Keep automatic selection for a single eligible company. Regular employees see only open internal
  vacancies. Recruitment users see permitted vacancies. Protect applicant data and resumes.
- Check remaining openings before hiring. Block closed or filled vacancies and prevent concurrent over-hiring.
- Keep candidate identities separate from employees. Support manual entry without a resume and
  resume-assisted entry. HR reviews and corrects extracted values before saving or submitting.
- Support text PDFs and DOCX for extraction. Exclude OCR, image parsing and legacy DOC conversion.
  Offer manual entry for scanned or unreadable files.
- Create new hires explicitly in DRAFT profile state. Reuse profile review and activation.
- Use the supplied Offer Letter.docx and Appointment Letter.docx as the format references.

## REC-002 | Recruitment master setup

Migration 0015 adds tenant-level RecruitmentSource and InterviewType records. The existing
vacancy and application states remain system-controlled. The Applicant source text field is
unchanged. Future application and interview work will link the new records.

| HR Master Setup entry | HRMS API resource | Required fields | Explicit seed |
| --- | --- | --- | --- |
| Recruitment Source | recruitment-sources | source_code, source_name | 11 sources |
| Interview Type | interview-types | type_code, type_name | 7 types |

Use the existing master form for description and active state. Codes are trimmed, uppercased
and unique within a tenant even after deactivation. Limits are 20 characters for codes and
100 for names. GET and POST use /api/v1/hrms/{resource}/. GET, PATCH and DELETE use the
record UUID. DELETE deactivates the record. PATCH is_active to reactivate. Use the detail
history/ action to review changes. Check role and menu access before enabling these screens.

### Owner rollout and verification

Review the migration plan and run the following in the backend development environment.
Use an isolated test database for pytest. Replace TENANT_UUID with the intended tenant ID.
Review conflicts before running each seed without --dry-run. Normal default seeds are unchanged.

```bash
.venv/bin/python manage.py makemigrations hrms --check --dry-run
.venv/bin/python manage.py migrate hrms --plan
.venv/bin/python -m pytest modules/hrms/tests/test_recruitment_masters.py modules/hrms/tests/test_organization_masters.py modules/hrms/tests/test_master_catalogue.py modules/hrms/tests/test_master_edits.py -q
.venv/bin/python manage.py spectacular --validate > /dev/null
.venv/bin/python manage.py migrate hrms 0015
.venv/bin/python manage.py seed_hr_masters --tenant TENANT_UUID --master recruitment-sources --dry-run
.venv/bin/python manage.py seed_hr_masters --tenant TENANT_UUID --master interview-types --dry-run
```

Refresh the project OpenAPI contract through the existing generation workflow before running
`pnpm gen:api` and `pnpm --filter @platform/web typecheck` from frontend. Verify both menus with
authorized and restricted assignments. Test trimming, duplicate rejection, edits, deactivation,
reactivation, history and tenant separation. Repeat seeds and confirm no existing edits are lost.

## Current implementation and gaps

The HRMS module exports JobPosting and Applicant. The existing jobs and applicants routes support
vacancy management, application movement and hiring. The applicant endpoint accepts multipart uploads
and exposes a private download route. The Candidates screen takes its company from the selected vacancy.
The vacancy form auto-selects the only available active company.
With multiple companies require explicit selection and carry the vacancy company into hiring.

RecruitmentAccess grants safe job reads to tenant users. REC-003 applies visibility checks
to list and detail queries, including direct ID requests.
Keep internal job responses free of confidential compensation and applicant fields.
The existing recruitment.manage permission covers hiring. Check role scope before each operation.

The current service accepts forward jumps, including applied to offered, and closes a vacancy after
the hire count reaches capacity. It creates an employee using the applicant email as work email.
REC-003 explicitly creates draft profiles. Verify that leave is allocated only through activation.
Existing behavior and test definitions are evidence of the baseline, not Phase 4 acceptance results.

## Proposed data model and migration order

Follow the [database crosswalk](HRMS-DATABASE-GAP-ANALYSIS.md). Use additive migrations after the
current 0014 import migration, checking the actual migration head before implementation. The following
groups describe dependencies. Final table names and migration numbers remain open.

| Order | Records and relationships | Compatibility work |
| --- | --- | --- |
| 1 | Recruitment source, interview type, vacancy and application statuses | Reuse stable catalogue codes. Decide which statuses need configuration. Keep transition rules in services. |
| 2 | Extend JobPosting with vacancy code, company, branch, grade, visibility, experience range, qualification, responsibilities and restricted salary range. Link skills through VacancySkill. | Retain existing fields and open/close actions. Review ambiguous legacy company links before enforcing constraints. |
| 3 | Candidate owns qualifications, experience and versioned documents. Keep skills and languages mapped to existing masters. | Preserve source records and resume access. Review possible duplicate identities before merging. |
| 4 | Extend Applicant as the application joining one candidate to one vacancy. Add status history and reference the submitted resume version. | Preserve application IDs, employee links and tenant/job/email uniqueness during transition. Prevent duplicate candidate applications per vacancy. |
| 5 | Vacancy rounds, application schedules, panel membership and individual feedback | Preserve prior rounds and invitation history. |
| 6 | Versioned candidate CTC, offer linked to a specific CTC version, verification records and appointment letter versions | Preserve issued documents and decisions. Decide how to store extraction reviews and letter versions. |
| 7 | Checklist master, employee onboarding case and case-specific tasks referencing employee documents | Snapshot applicable requirements and track assignment, due date, submission, verification and completion. |

Keep legacy reads working until the owner has reconciled counts, duplicate keys, tenant ownership and
missing links. Repeat a dry run to check idempotency. Never infer a legacy company from list order.
Use tenant-owned models, scoped selectors, transactional services, audit events and the outbox for
cross-module effects. Keep existing API clients compatible and regenerate the schema with owner
handoff when API contracts change.

## Proposed screens and service behavior

### Vacancies and hiring

HR creates a draft, opens it, reviews applications and may close it manually. Generate a vacancy
identifier on save. Validate company master links, positive capacity and date ranges. Prevent a
capacity reduction below the hired count. Reopening requires available capacity, valid masters and a current or blank deadline.

Serialize hires against the same vacancy. Within one transaction lock and reload the vacancy and
application in a consistent order, check access, stage, open status and remaining slots, then link
the employee and close the last slot. A retry must not create another employee. Test two eligible
applications competing for one opening. Preserve the existing identity for an internal hire.

### Candidate entry and resume review

1. Select a vacancy and choose manual entry or Upload Resume & Auto-Fill.
2. Validate file type, content and configured size limits. Handle uploads in private storage.
   Extract text locally from PDF or DOCX with bounded processing. Return a clear manual fallback
   when the text is absent, incomplete or unreliable. Preserve HR edits during retries.
3. Present editable suggestions alongside the resume. Flag uncertain values and missing required
   fields. Match qualifications, skills and languages to authorized masters without creating new
   master records. Do not infer language proficiency or invent dates.
4. Show potential duplicates by email and phone only within the permitted scope. HR can link a
   previous candidate to another vacancy. Never merge records solely on a contact match.
5. Save Draft or Submit after HR review. Parsing alone must not create a candidate or employee.
   Define retention for abandoned uploads and restrict downloads to authorized users.

Proposed API additions under the HRMS base include candidate resume parsing, duplicate checks,
candidate create/edit and authorized resume version upload/download. Keep jobs and applicants
routes available during migration. Validate form inputs through feature schemas and call the API
through query hooks. No external AI processing is approved. Provider configuration alone does not
establish a working parser. Any future AI integration must avoid personal data in logs, use the
user's authorized Django API access and require explicit confirmation for writes.

### Interviews, compensation and letters

Schedule one or more interview rounds. Personalize the invitation with the candidate and position.
Track pending interviews, selection, rejection and hold for another round. Retry delivery without
duplicate invitations. Limit interviewers to assigned feedback. Decide whether rounds may be skipped.

Record the agreed CTC version and generate a preview using the original letter layout, header,
footer, signatory and compensation annexure. Replace all sample values. Bind a released offer to
its vacancy, role, reporting line, location, joining deadline and CTC snapshot. Record acceptance,
decline, withdrawal and any revised offer separately. Link the appointment to the accepted offer,
effective joining date, compensation and versioned employment terms. Keep earlier versions immutable.

The proposed external sequence is selection, final CTC, offer release, acceptance, required checks,
then draft employee creation. The workflow diagrams also show dashboard delivery after employee
creation. Confirm the release order and pre-activation access model before implementation.

### Employee conversion and joining

| HR-reviewed source | Proposed destination |
| --- | --- |
| Candidate name, phone and personal contact | Employee name fields, phone and personal_email. Collect work email separately. |
| Education, training, experience, skills and languages | EmployeeQualification, EmployeeTraining, EmployeeExperience, EmployeeSkill and EmployeeLanguage |
| Vacancy and agreed employment terms | Company, branch, department, designation, grade, location, employment type and joining date. Confirm reporting manager separately. |
| Approved documents and photo | EmployeeDocument and profile photo with controlled transfer and provenance |
| Agreed package | Reviewed effective SalaryStructure and SalaryComponent mapping before payroll use |

Use stable source references and explicit row IDs for repeated sections. Check the converting user's
rights against employee profile services. Respect tenant-wide employee code uniqueness. Do not
allocate leave or provision login automatically for drafts. Collect bank, statutory, nominee and
declaration details through the protected employee workflows. Keep medical and conviction questions
disabled pending privacy review.

Assign the released letter and applicable PF and ESIC forms to the intended employee. Support
view/download of letters and edit/save/submit of permitted forms. HR verifies evidence, records
reasons for correction and sends reminders only for outstanding tasks. Block completion while
mandatory applicable tasks remain unresolved. Track employee and verifier sign-off separately.

## Open decisions and source conflicts

Review the original files in `docs/sources/business-documents/` and diagrams
`docs/sources/workflow/1_Onboarding.jpg` through `5_Onboarding.jpg` with the business owners.

- HR to confirm vacancy, candidate, application and employee numbering, direct hires, reopening,
  stage skips, approval roles, final signatories and legal company name across letter body and footer.
- Offer text refers to Annexure A while its heading says Annexure 1. Confirm one reference.
- The offer requests two passport and two stamp photos. The joining checklist requests four
  passport photos and has a narrower address-proof list. Confirm accepted evidence and fresher rules.
- Checklist categories are age, address, PF identity details, PAN, bank proof, academic records,
  salary evidence, prior employment proof where applicable, photos and resume. Track original
  verification for salary and experience evidence. Confirm applicability before seeding defaults.
- Finance to reconcile Sheet1 gross-first and CTC-first options, PF differences, TDS treatment,
  fixed values, bonus mapping and the external reference in Sheet4. Sheet4 compares tax schemes.
  Do not treat sample formulas as approved payroll rules.
- HR and privacy reviewers to decide retention, file visibility, signature method, draft access
  and external processing policy. Keep candidate records out of public vacancy responses.

## REC-003 manual vacancy management

Open Recruitment & Onboarding > Vacancy Management at `/hrms/vacancies`. Save a draft,
then open it directly. There is no approval step. Search by number or title, filter by company,
department or status, and review field names and actions in History. Candidates links to
`/hrms/recruitment?job=<id>`. The vacancy list loads authorized pages and filters locally.

- Migration 0016 retains existing jobs. Review company and visibility before saving legacy jobs.
  Company is fixed once assigned. Saving assigns a tenant-specific VAC-YYYY-NNNN number.
  The UI requires department and designation. Older API clients may omit both.
- Set the employment type used on the employee and optionally select a master classification.
  Only active master choices are offered. Review unavailable links before replacing or clearing them.
  Skill links are deactivated and can be reused. Experience is in years and CTC is annual.
- The jobs API supports GET, POST and PATCH under `/api/v1/hrms/jobs/`, with GET choices,
  GET detail history and POST open and close actions. Filter by search, company, department and status.
  External marks visibility only. This feature does not publish to external sites.
- Employee board access requires View on Vacancy Management under menu RBAC. Self scope allows
  list and detail only. The board lists open internal or both vacancies for active companies
  in the tenant through the closing date. It omits CTC, hiring manager and applicant data.
  A passed deadline hides a vacancy and blocks applications and hires. HR can still close it.
- Recruitment management requires tenant scope and recruitment.manage. Review Vacancy Management
  View, Add and Edit grants and Candidates permissions separately. Custom roles derive
  recruitment.manage from Candidates Edit. Check inherited module and parent rights.
- Hires lock the vacancy and applicant, require an offered applicant, and create a draft
  employee in the vacancy company. The final hire closes the vacancy. Increase capacity to
  reopen a full vacancy. Existing onboarding review and activation continue separately.

### REC-003 owner verification

From backend, use an isolated test database. Run the simultaneous hire test on PostgreSQL.
Review migration and navigation plans before applying to the intended tenant.

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations hrms --check --dry-run
.venv/bin/python manage.py migrate hrms --plan
.venv/bin/python -m pytest modules/hrms/tests/test_vacancy_management.py modules/hrms/tests/test_vacancy_api.py modules/hrms/tests/test_payroll_recruitment.py modules/hrms/tests/test_role_sessions.py -q
.venv/bin/python manage.py spectacular --validate
.venv/bin/python manage.py migrate hrms 0016
.venv/bin/python manage.py seed_navigation --tenant TENANT_UUID --dry-run
.venv/bin/python manage.py seed_navigation --tenant TENANT_UUID
```

Replace TENANT_UUID with the target tenant UUID. Refresh the OpenAPI contract using the
project workflow. From frontend run `pnpm gen:api`, `pnpm --filter @platform/feature-hrms typecheck`
and `pnpm --filter @platform/web typecheck`. Refresh the signed-in session and verify grants.
Check draft, edit, open, close, reopen, full capacity, the employee board and direct URLs.
Confirm that the employee role cannot access choices, history, compensation, or applicants.

## REC-004 candidate management

Open Recruitment & Onboarding > Candidates. Use Add candidate for manual entry or choose
a resume. The vacancy application screen also lets HR find an existing profile. Search by
name, phone, email or employer. Filter by draft or submitted. Existing unlinked applicants
remain under Vacancy applications. Migration 0017 preserves their IDs, files and employee
links and does not infer identity from names, phone numbers or email addresses.

### Review and application rules

- Enter at least a first name to save a draft. A submission also requires an email and an
  open vacancy with remaining capacity. Check the review box after edits.
- The local parser proposes values in untouched empty fields. Inspect the extracted text
  and check names, dates, contact numbers, compensation units and qualifications. Enter
  employment history manually. Select active masters for skills, languages, education and source.
  An ambiguous or missing label needs manual selection. No master is created from resume text.
- The directory checks email case-insensitively and compares phone digits. Use consistent
  country codes. Review possible matches, then open an existing profile or explicitly
  acknowledge a separate identity. Opening another profile discards unsaved edits.
- A candidate may apply to several vacancies. Submitting a second application to the same
  vacancy is blocked. Saving profile changes keeps earlier applications and resume versions.
  Reopen the profile if someone else changed its revision. Submission creates an application,
  while hiring remains a separate action.
- Profile revisions preserve education, employment, skill and language rows. A profile with
  any submitted application remains marked submitted. Older applicants need a separate
  reconciliation decision before linking them to candidate profiles.

### Resume handling

Use one PDF or DOCX up to 5 MiB. Linux deployments need Poppler's pdftotext on the backend
process PATH. PDF processing reads up to six pages with a five-second deadline and a
200,000-byte output limit. DOCX extraction reads standard Word body XML with at most 300
archive entries, 20 MiB expanded data and 3 MiB of document XML. The text preview is
limited to 50,000 characters. Images, scanned pages, legacy DOC, OCR and external AI are
outside this workflow. If extraction fails, continue manually. A valid document without
readable text can still be attached.

Preview runs without creating a profile or retaining a resume in application storage.
A reviewed save with a new file stores immutable resume bytes in CandidateResume in the
tenant database. A submission links the latest version at that time. Preview of a saved
version downloads privately and extracts text again. Review backup size, retention, access,
upload limits, malware scanning and Poppler maintenance before production. File format checks
do not establish that a document is safe to open. Do not log resume text or contact queries.

### Candidate API

The existing Candidates permission and recruitment.manage protect the tenant-scoped API
under `/api/v1/hrms/candidates/`. Review View, Add and Edit rights. Resume downloads are
audited and returned as attachments with private, no-store caching.

| Method and relative path | Purpose |
| --- | --- |
| GET collection or `{id}/` | Paginated directory or candidate detail with application and version metadata |
| GET `choices/` | Active sources, qualifications, skills and languages |
| POST `parse-resume/` | Multipart resume to editable suggestions, warnings and preview text |
| POST `duplicates/` | Email and phone review with optional excluded profile ID |
| POST collection or PATCH `{id}/` | Reviewed profile and optional application |
| GET `{id}/resumes/{version}/` | Authorized download of a specific version |

Send JSON or multipart with a JSON-encoded payload field and optional resume file. PATCH
expects a complete editable profile including revision and the four child lists. Use
reviewed, submit and duplicates_reviewed flags. A failed submission rolls back the profile
and resume writes in the same transaction.

### REC-004 owner verification

Run from backend with an isolated test database for pytest. Check the migration plan before
applying. The Poppler integration tests skip when pdftotext is unavailable.

```bash
pdftotext -v
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations hrms --check --dry-run
.venv/bin/python manage.py migrate hrms --plan
.venv/bin/python -m pytest modules/hrms/tests/test_candidate_management.py modules/hrms/tests/test_candidate_api.py modules/hrms/tests/test_resume_parser.py modules/hrms/tests/test_vacancy_management.py modules/hrms/tests/test_vacancy_api.py modules/hrms/tests/test_payroll_recruitment.py modules/hrms/tests/test_role_sessions.py -q
.venv/bin/python manage.py spectacular --validate
.venv/bin/python manage.py migrate hrms 0017
```

Refresh the project OpenAPI contract through the existing workflow, then run from frontend:

```bash
pnpm gen:api
pnpm --filter @platform/feature-hrms typecheck
pnpm --filter @platform/web typecheck
```

Verify manual and assisted entry, HR corrections during a second upload, duplicate review,
stale saves, two vacancies on one profile, repeat rejection, old version downloads, revoked
access and existing applicant visibility. Use synthetic resumes for acceptance testing.
