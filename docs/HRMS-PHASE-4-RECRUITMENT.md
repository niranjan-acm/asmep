# Phase 4 | Recruitment and onboarding

## REC-010 through REC-014

Use a synthetic case until HR reviews the generated templates and the owner completes
the checks below. The employee portal is separate from the regular employee account.
The five HR screens require tenant scope, pre-onboarding visibility and the corresponding
menu view right. Grant approval only to the people responsible for the action.

| Step | Screen | Gate |
| --- | --- | --- |
| REC-010 | My Onboarding, Documents Upload | Complete the profile first to see education, training and employment requirements. Upload age, address, Aadhaar, PAN, bank, photo, resume and signature evidence. Show originals where requested and bring four photos. |
| REC-011 | Joining Forms | HR sets EPF and ESIC applicability and employer codes. Employees complete one EPF Form for declaration and nomination, plus ESIC Form when applicable. |
| REC-012 | Declaration & Submission, Document Verification | The employee confirms the declaration and place. HR checks latest versions, returns corrections with a reason or confirms originals, physical photos, background and references after submission. |
| REC-013 | Joining Confirmation, Appointment Letters | HR records actual joining and active assignments. Generate and review a draft PDF before issuing. The employee or HR uploads the employee-signed appointment PDF. |
| REC-014 | Employee Activation | An authorized admin verifies the signed copy and provisions the regular login. Share the one-time setup token privately. Restricted sessions end, the reservation becomes a hire and the existing profile activation allocates leave. |

The dashboard shows outstanding evidence and requested corrections. No reminder
emails are sent. For experienced hires, use a salary certificate or three distinct
salary slips, plus relieving letters. Uploads accept PDFs and JPEG/PNG images up
to 5 MiB. Photos and signatures are images up to 2 MiB. Resumes accept PDF or DOCX.
Signed appointments require PDF. Active document-type limits may narrow these choices.
File checks cover size, type and basic structure. They do not scan for malware.
Store the existing HRMS_PRIVATE_KEY securely with a separate recovery copy.
Encrypted evidence, statutory forms and appointment files live in the tenant database.
Downloads and statutory printouts contain private information. Keep them off shared devices.

The generated statutory PDFs are review copies with signature spaces. Check them
against the original forms before any official use. HR must review company terms,
signatory, location and the salary annexure in the appointment PDF before issue.
No signature image from the original template is copied. The uploaded signed PDF
is reviewed manually. Activation does not create a payroll salary structure.

### Owner checks for REC-010 through REC-014

Back up the target and inspect migrations before applying. Keep the same private key.
Use an isolated test database. From backend with the virtual environment active run

```bash
python manage.py check
python manage.py makemigrations hrms --check --dry-run
python manage.py migrate hrms --plan
pytest modules/hrms/tests/test_onboarding*.py modules/hrms/tests/test_pre_onboarding*.py modules/hrms/tests/test_offer*.py modules/hrms/tests/test_employee_profile.py modules/hrms/tests/test_employee_records.py modules/hrms/tests/test_role_sessions.py -q -rs
python manage.py spectacular --validate > /dev/null
```

After reviewing the plan and test results, apply the pending migrations through 0028
and review the navigation dry run. Replace TENANT_UUID with the target tenant identifier.

```bash
python manage.py migrate hrms
python manage.py seed_navigation --tenant TENANT_UUID --dry-run
python manage.py seed_navigation --tenant TENANT_UUID
```

Run `make schema` at the root, then `pnpm gen:api` and both HRMS and web typechecks
from frontend. Review role assignments after seeding. Activation requires an active
system EMPLOYEE role, account creation rights and employee master approval.

Test restricted GET and POST at `/api/v1/hrms/onboarding-portal/joining/`.
HR uses GET `/api/v1/hrms/joining/{menu}/` and GET or POST on its `{case_id}/` child.
POST includes the current revision and op. Use multipart for uploads. Validate
cross-tenant and wrong-role denial, stale tabs, rejected uploads, read-only sections,
resubmission, no-show before joining and blocked release after joining. Check the
PDF converters on Linux with LibreOffice and pdftotext. The automated workflow test
uses mocked converters. Confirm appointment revisions, separate signer and reviewer
access, one-time password setup, revoked portal sessions, hire counts, leave and
the deferred employee-created event. Verify rollback and concurrent requests on
the target database before enabling real employee access.

## REC-009 | Employee information

The restricted portal exposes 12 employee information sections under My Onboarding.
Progress counts completed applicable sections only. The percentage covers employee
information only. The last step opens the joining document checklist.
REC-010 owns evidence uploads. REC-011 owns EPF Form and ESIC Form. REC-012 owns
declaration, submission, HR corrections and verification. Migration 0024 includes
submission and correction tables for that later workflow.

### Owner checks for REC-009

Back up before migration. Preserve the existing Fernet key in HRMS_PRIVATE_KEY outside
the source tree. A valid stable key is required for encrypted drafts and sensitive
values even when legacy encryption is disabled. Never replace a key used for stored
records without a migration. Portal reads do not decode legacy plaintext markers.
Use synthetic records for testing. Confirm collection policy for identity, health
and conviction data with HR before enabling real use.

From backend with the project environment active, check the plan and use an isolated
test database for pytest.

```bash
python manage.py check
python manage.py makemigrations hrms --check --dry-run
python manage.py migrate hrms --plan
pytest modules/hrms/tests/test_onboarding*.py modules/hrms/tests/test_pre_onboarding*.py modules/hrms/tests/test_employee_profile.py modules/hrms/tests/test_employee_records.py -q -rs
```

After review and passing checks, apply `python manage.py migrate hrms` on the target.
Validate and regenerate OpenAPI using the project workflow, then run `pnpm gen:api`
from frontend. Verify GET progress/, GET sections/{section}/ and POST save-section/
under /api/v1/hrms/onboarding-portal/. Only the restricted session determines the
employee. Use the returned revision for draft, complete and skip requests.

- Confirm active relationship, qualification, language and skill options in the tenant.
  For married employees the spouse relationship name must be Spouse, Husband or Wife.
- Review active mandatory Document Type codes. Recognized codes include PAN, PAN CARD,
  AADHAAR, AADHAR, their CARD variants, PASSPORT, DL and DRIVING LICENCE or LICENSE.
  Spaces, underscores, hyphens and case are ignored. Other codes do not require numbers.
  Document uploads and verification remain separate.
- Sign in with a draft case. Verify transferred data, read-only login email and role
  details, copy present address, repeated entries, training and fresher skips, and
  two references. Check a draft after logout and login. Test stale saves in two tabs.
- Confirm saved protected numbers and sensitive narratives are omitted on reload.
  Blank replacements retain saved values. Check tenant separation, invalid row IDs,
  session revocation, missing key behavior, audit rollback and mobile navigation.
- Check that changing marital status reopens completed family details. Confirm no
  workforce access, vacancy changes, final submission or employee activation.

## REC-008 | Employee invitation and restricted login

The case stays initiated while invitation status tracks access separately. HR needs
pre-onboarding view and approve rights plus the existing offer access. Open a case,
choose View invitation, then Send invitation. Resending invalidates the older link,
credentials and sessions before attempting delivery. A failed resend requires a new
invitation. Revoking access preserves the vacancy reservation. Cancellation and no show
release the opening and revoke portal access in the same transaction.

The portal uses `/onboarding`. Configure the web host to serve the SPA on that path.
The employee opens the seven-day single-use link, sets a password and receives a
30-minute session held in memory. Reloading requires sign-in with the login ID from
the email or dashboard (tenant slug, dot, employee code). Password changes invalidate
all sessions. The app checks session validity on requests and refreshes the dashboard
every 30 seconds while visible. Regular employee activation stays separate.

My Onboarding is the parent menu. REC-009 enables the employee information sections.
My Documents provides the current case's own offer PDF. Appointment letters
remain pending. The employee cannot use this session as a workforce login.

### Local invitation preview

Use a local development settings profile and synthetic data. Set these environment
variables before restarting the backend. Use the actual trusted frontend origin.

```dotenv
ONBOARDING_ORIGIN=http://localhost:5173
ONBOARDING_PREVIEW=true
ONBOARDING_EMAIL_ENABLED=false
```

Preview requires DEBUG and explicit opt-in. Send invitation produces an Open local
invitation preview link in the HR screen. It sends no email. The link is only shown
in the creation response. Treat it as a credential. Resend to replace a lost link.
Disabling preview blocks test credentials and sessions. Do not use preview for real hires.

### Email delivery

In a deployed environment set ONBOARDING_ORIGIN to the trusted HTTPS web origin,
ONBOARDING_PREVIEW=false and ONBOARDING_EMAIL_ENABLED=true. Configure
ONBOARDING_SMTP_HOST, ONBOARDING_SMTP_PORT (default 587), ONBOARDING_SMTP_USER,
ONBOARDING_SMTP_PASSWORD and ONBOARDING_FROM_EMAIL via the environment.
The dedicated SMTP connection uses STARTTLS. Sent means SMTP accepted the message.
Do not log request bodies, authorization headers, invitation links or preview responses.
Configure shared rate limiting at the gateway for multi-worker deployments.

### Owner checks for REC-008

Back up before applying migrations. Run tests on an isolated test database from backend.

```bash
python manage.py check
python manage.py makemigrations hrms --check --dry-run
python manage.py migrate hrms --plan
pytest modules/hrms/tests/test_onboarding_invitation.py modules/hrms/tests/test_onboarding_auth.py modules/hrms/tests/test_onboarding_portal.py modules/hrms/tests/test_pre_onboarding*.py modules/hrms/tests/test_role_sessions.py -q -rs
```

Review the plan for 0023_onboarding_invitation and apply with
`python manage.py migrate hrms` after passing checks. Regenerate OpenAPI and the
TypeScript client through the repository workflow. Verify the HR case invitation and
manage-invitation routes, and the six routes under `/api/v1/hrms/onboarding-portal/`.
Protected requests use the Onboarding authorization scheme. Keep the client skipAuth
option limited to this isolated flow.

Check send, preview, password setup, duplicate use, login, offer download and logout
in a separate browser session. Verify denied regular APIs and cross-tenant access.
Check revocation, resend, cancellation and no show with disposable cases. Check actual
mail delivery separately with an authorized staging mailbox. No real invitations were
sent during development.


## REC-007C-K | Draft conversion and vacancy reservations

This section supersedes earlier direct hire and offer verification instructions.
From Offers, open the latest accepted offer and choose Start pre-onboarding. Check the
signed evidence, finalized CTC, vacancy company and expected date. Leave the employee
code blank for the next tenant number. The default sequence uses AS and at least four
digits. Verify the prefix before rollout. Existing and historical employee codes are
claimed by migration 0022. Manual overrides and releases require approval rights.

Starting a case reserves an opening and creates a draft employee without a regular
login, leave allocation or normal employee creation event. The compatibility hire
endpoint also starts a case. Available capacity equals openings minus hires and
reservations. A reserved vacancy can still have open status at zero availability.
Review the case history for incomplete candidate sections. The original application
retains the resume link. Signed offer and salary remain linked to their revisions.

Cancel and No show require reasons. No show is available from the expected joining day.
Both preserve the employee code, case, offer evidence and history, mark the application
withdrawn and release capacity. The same application cannot be restarted.
Invitation is a separate HR action. Keep legacy verification evidence. New final checks await
document submission in REC-012. Confirm joining and convert reserved to hired in REC-013.
Review the deferred employee event and regular access before activation in REC-014.

### Owner checks for REC-007

Use a backed-up environment and an isolated test database. Run from backend.

```bash
python manage.py check
python manage.py makemigrations hrms --check --dry-run
python manage.py migrate hrms --plan
pytest modules/hrms/tests/test_pre_onboarding*.py modules/hrms/tests/test_employee_code.py modules/hrms/tests/test_offer*.py modules/hrms/tests/test_vacancy*.py modules/hrms/tests/test_payroll_recruitment.py modules/hrms/tests/test_interview*.py modules/hrms/tests/test_role_sessions.py modules/hrms/tests/test_employee_import*.py -q -rs
```

After passing checks, apply the HRMS migration and seed navigation for the intended
tenant. Refresh the session and confirm menu grants, including employee creation,
offer access and pre-onboarding view, add and approve. Regenerate OpenAPI and the
TypeScript client through the repository workflow. Verify the new endpoints under
`/api/v1/hrms/onboarding-cases/` and the changed hire response semantics.
Exercise the last opening from two sessions. Confirm only one draft exists, no
regular login is available and cancelling releases exactly one opening. Check
cross-tenant access, missing evidence, prior verification, date limits and code reuse.


## REC-007A-1 handoff, 26 December 2026

At this checkpoint the offer gate applied before conversion. The owner approved a change
to collect documents before final verification. Plan restricted draft onboarding after
signed acceptance. Review the differences in REC-007A-2 before editing hire logic.

The joining checklist covers age and address evidence, Aadhaar details for PF, PAN copy,
bank evidence, academic certificates and marksheets, latest salary slips or certificate,
prior relieving evidence where applicable, four passport photos and an updated resume.
Track originals for starred salary and employment evidence plus employee and verifier
signatures and dates. No fixed three-month salary slip rule was identified.

ESI Form 1 includes insured person, employer, previous employment, nominee, family and
temporary identity sections. EPF Form 2 includes PF nominees, shares, minor guardians,
EPS family, declarations and employer certification. The source PDFs have no interactive
fields. ESI was reviewed visually without OCR. Review Form 11 separately before designing
the workflow. Verify applicable forms and employer responsibilities before rollout.
Keep private document storage migration separate from onboarding implementation.


## ASMEP-REC-006C | Offer letters

Open Selected Candidates after finalizing a CTC. Generate Offer Letter opens the Offers route.
The first draft requires a user with tenant-wide CTC calculation access and Offers view, add
and approve. Edit allows signed acceptance, manual expiry, decline and optional email.
Approve authorizes direct issue, verification and withdrawal. Revisions also need add.
Salary renegotiation additionally requires CTC save and finalize rights.

Confirm the company, prefix, letterhead text, signatory, address, reporting line, role,
office and dates. Set the company defaults on first use. Validity defaults to seven days.
A nonzero monthly bonus is carved out of flexi. Review this assumption with HR before use.
Review both pages and the employer identity before issue. The adapted template uses text
branding and a typed signatory. It omits the sample signature, logo, footer identifiers
and fixed company introduction. Supply the approved introduction in the form.
The original business document remains separate.

Draft creation reserves a company and April financial year number. PDF conversion runs
synchronously using a separate LibreOffice profile. Generated files and signed evidence
are stored as tenant-owned binary records. Plan database capacity and restricted backups.
Issue uses the stored document. Acceptance requires an HR-reviewed PDF of at most 5 MiB.
File checks only inspect the extension, size and PDF markers. HR verifies the signature.
After the deadline, acceptance is blocked. Use Mark expired to record the state.
Only an accepted offer with both checks and a joining date within the agreed limit allows
conversion to a draft employee. Review existing Offered applications before rollout.
They will be blocked until reconciled with an accepted and verified offer.

Revision immediately supersedes the old offer and returns the application to Selected.
The prior files remain available. For a salary revision, calculate and finalize the replacement
before preparing another letter. A revised letter requires fresh acceptance and checks.

### Owner verification for REC-006C

- Provision python-docx, docxtpl and LibreOffice Writer in each runtime. Include the DOCX
  template in the deployment package. Check the PDF output with the deployed fonts.
- Run Django checks, compare model state and review migration 0021 before applying it.
  Test offer services, document handling, API, permissions, vacancy, hiring, CTC and roles.
- Verify the existing Offers grants. Regenerate the OpenAPI schema and API client with
  the project workflow. Check the multipart decision and binary download endpoints.
- Exercise draft, PDF preview, issue, signed acceptance, revision, decline and verification
  with synthetic data. Check concurrent issue and hire requests on PostgreSQL.
- Email is off by default. Configure Django mail and sender before explicitly setting
  HRMS_OFFER_EMAIL_ENABLED=1. Verify with a test mailbox before rollout. Delivery is
  synchronous and a transport timeout can leave delivery uncertain. Check before resending.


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

REC-005 requires selection before an offer. The hiring service closes a vacancy after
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
duplicate invitations. Limit interviewers to assigned feedback. An interview waiver requires an HR reason.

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

## REC-005 application tracking and interviews

### HR workflow

1. Open Recruitment & Onboarding > Job Applications. Search candidate names, job titles
   or vacancy codes and filter by stage. Candidates > Track applications filters by vacancy.
2. Move an application from applied to screening to shortlisted. Select Schedule round,
   choose an active interview type, a coordinator and one or more distinct panel members.
   Choose employees with active logins in the vacancy company. Enter local date and time,
   duration (10 to 480 minutes) and an HTTPS meeting link, location or phone instructions.
3. Interview Schedule shows the round, revision, panel feedback and invitation attempts.
   The scheduling form converts the browser time to an absolute instant. The backend rejects
   overlapping panel appointments and overlapping bookings for a linked candidate.
   A second round requires completion or cancellation of the previous one.
4. Deliver the personalized invitation manually. Mark sent or failed and prepare a retry
   after a failure. Attempts are numbered per revision. A repeated or stale retry is rejected.
   No email provider, automatic sending, reminders or cancellation notices are enabled.
   HR must communicate changes and cancellations. Rescheduling requires a reason and no
   submitted feedback. It preserves the old schedule and voids pending invitations.
5. My Interviews shows assigned slots. After the start time each panel member submits
   five ratings from 1 to 5, remarks and a recommendation. Feedback is final and independent.
   All panel submissions complete the round. Recommendations do not change the HR decision.
6. HR may schedule another round or move to selected. Without a completed interview, selection
   requires a reason. This includes direct selection from applied or screening. The older
   applicants move endpoint enforces the same transitions. Direct applied to offered is blocked.
7. HR can hold, reject or withdraw with a reason. Finish or cancel pending interviews first.
   Resume a held application at its prior stage. Hired, rejected and withdrawn are terminal.
   Selected Candidates lists currently selected applications. Only selected may progress to
   offered. Hire through the existing vacancy flow. Selection alone creates no employee.

The application timeline records new activity from deployment onward. Existing application
IDs and stages remain unchanged. Historical events before migration 0018 are not reconstructed.
Legacy applicants without a candidate link cannot be checked for cross-vacancy time conflicts
by candidate identity.

### Permissions and API

All endpoints below are relative to /api/v1/hrms/. The existing recruitment.manage right
and tenant-scoped menu permissions apply to HR. Review each grant after seeding navigation.
Use a self or tenant assignment with My Interviews View and Edit for panel members.
Panel assignment alone does not grant menu access. Never grant Candidates Edit solely to
collect feedback. The panel response excludes other feedback, contact email, pay and resumes.

| Menu | Endpoint | Operations |
| --- | --- | --- |
| Job Applications | job-applications/ | View list and detail timeline, Edit move |
| Interview Schedule | interviews/ | View list and choices, Add schedule, Edit reschedule, cancellation and delivery |
| My Interviews | my-interviews/ | View assigned slots, Edit own feedback |
| Selected Candidates | selected-candidates/ | View selected list. Decisions and timeline use Job Applications permissions. |

### REC-005 owner verification

Use an isolated test database. Run the two concurrent booking and hiring checks on PostgreSQL.
Review the plan and dry run before applying migration 0018 and the navigation seed.
Replace TENANT_UUID with the intended tenant. Existing role grants need separate review.

```bash
python manage.py check
python manage.py makemigrations hrms --check --dry-run
python manage.py migrate hrms --plan
python -m pytest modules/hrms/tests/test_interview_management.py modules/hrms/tests/test_interview_api.py modules/hrms/tests/test_interview_permissions.py modules/hrms/tests/test_payroll_recruitment.py modules/hrms/tests/test_candidate_management.py modules/hrms/tests/test_candidate_api.py modules/hrms/tests/test_vacancy_management.py modules/hrms/tests/test_vacancy_api.py modules/hrms/tests/test_role_sessions.py -q
python manage.py spectacular --validate
python manage.py migrate hrms 0018
python manage.py seed_navigation --tenant TENANT_UUID --dry-run
python manage.py seed_navigation --tenant TENANT_UUID
```

Refresh the OpenAPI contract through the project workflow. From frontend run:

```bash
pnpm gen:api
pnpm --filter @platform/feature-hrms typecheck
pnpm --filter @platform/web typecheck
```

Sign in as HR and two different panel members. Verify role changes and tenant isolation,
overlap checks, rescheduling history, invitation retries, independent feedback, another round,
hold and resume, a reasoned waiver, selection, offer and hiring. Verify the leave Applications
menu still goes to leave management.
