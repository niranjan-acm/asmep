# Phase 9. HR Policies and Compliance

ASMEP-POL-FULL-IMPLEMENT, 1 January 2027. Local source and static checks complete.
Owner verification and D08 approval remain open. Performance is on hold.

## Rollout order

1. Review migration 0032, run the isolated checks below and confirm a recoverable backup.
   The employee creation and activation paths query policy audiences. Apply the migration
   before enabling the updated application. Do not run the new code against 0031.
2. Confirm that the application can read its existing HRMS_PRIVATE_KEY. Preserve the
   same key across deployments. Do not share keys or private documents in test logs.
   Verify LibreOffice for PDF generation and request limits for base64 PDF uploads.
3. Review both groups in the navigation preview. The scoped seed adds ten masters
   under Core Master Setup and manages 22 operational destinations under HR Policies
   & Compliance. It preserves Policy Versions, Acknowledgements, Statutory Forms
   and Confidential POSH Workflow. It does not provision roles or activate accounts.
4. Check inherited grants before use. Configure explicit menu grants and test each
   selected role with synthetic records. An inherited view grant alone does not
   authorize confidential case review.
5. Run browser and document checks with test accounts before using actual records.

## Owner verification

From the backend directory with the project environment active, use an isolated test database.

```bash
python3 manage.py check
python3 manage.py makemigrations hrms --check --dry-run
python3 manage.py migrate hrms --plan
pytest modules/hrms/tests/test_compliance*.py -q -rs
pytest modules/hrms/tests/ -q -rs
python3 manage.py spectacular --validate --fail-on-warn > /dev/null
echo $?
```

Stop on errors or unexpected migration changes. After review, use the intended
environment and replace TENANT_UUID with the selected tenant identifier.

```bash
python3 manage.py migrate hrms 0032_policy_compliance
python3 manage.py showmigrations hrms
python3 manage.py seed_navigation --tenant TENANT_UUID --compliance-only --dry-run
```

After accepting the preview, apply it once. The second preview should show no changes.

```bash
python3 manage.py seed_navigation --tenant TENANT_UUID --compliance-only
python3 manage.py seed_navigation --tenant TENANT_UUID --compliance-only --dry-run
```

From the repository root with the backend environment active, refresh the API contract.

```bash
make schema
cd frontend
pnpm gen:api
pnpm exec tsc --noEmit --incremental false -p features/hrms/tsconfig.json
pnpm exec tsc --noEmit --incremental false -p apps/web/tsconfig.json
```

## Workflow and acceptance

- Use the ten effective-dated masters for policy categories and types, compliance
  categories, types and frequencies, statutory forms, grievance categories,
  disciplinary actions, committees and notice templates. Search, edit, inspect
  history and deactivate. Check that inactive values cannot be selected for new records.
- Create a company policy and upload a numbered PDF. Reviewers can open, approve,
  return or reject it. An author cannot approve their own document. Submit corrections
  as a new version. Publish on or after its effective date. Check withdrawal and
  supersession. Publish and assign are separate actions. Assign the new audience
  for each release. Old receipts remain tied to their version.
- Assign by company, branch, department, designation, grade, employment type or
  employee. Existing active staff populate immediately. New employee creation and
  profile activation check live rules. Use Refresh for later eligibility or transfers.
  Matching audiences share a single receipt with the first assigned deadline.
  Verify My Policies requires opening the version before confirmation. The receipt
  stores the version digest and timestamp. Opening a document cannot prove comprehension.
- Register an obligation with an officer and due date. Frequencies are once,
  monthly, quarterly, half-yearly, yearly and custom. Calendar reminders appear
  in the submission queue. A separate verifier accepts or returns the PDF and
  receipt. Verification creates the next recurring entry from the preceding due
  date, clamped to the target month. Custom obligations appear in Compliance Renewal.
  Check month end, leap years, officer changes and duplicate clicks.
- File statutory PDFs by reference and version. HR can file at company or employee
  level. Employees see their own records. Optional completed joining forms must
  belong to that employee. Reuse existing employee records without copying private
  onboarding payloads. The register tracks internal verification and receipts.
- Submit an ordinary grievance with optional evidence, assign an independent
  officer, investigate, reply, resolve, escalate or reopen. Keep confidential
  reports in the separate POSH workflow.
- Record an incident, draft a show cause notice or warning, have another user issue
  the PDF, receive a reply and record a decision and closure. Withdraw stale drafts.
  No automatic termination, payroll sanction or other employment status change.
- Review 13 projections in the dashboard and reports. Check Excel literal text,
  leading zeroes, PDF readability and source menu permissions. Case details,
  attachments, encrypted notes and grievance records are excluded.
- Use two tenants and two companies for negative checks. Test direct links, role
  switching, other employee IDs, expired assignments and concurrent actions with
  PostgreSQL. Confirm DD-MM-YYYY, empty tables, search, narrow screens and downloads.

## Access and confidential rollout

- Administrative operations require tenant HR or administrator access plus the
  menu action when role sessions are enabled. Personal operations require a linked
  active employee. Grant view for reading and downloads, add for filing, replies,
  assignments and acknowledgement, edit for investigations, resolution and refresh,
  approve for decisions and committee assignments, delete for master deactivation.
  Check the per-command mapping in services/compliance_register.py before rollout.
- A proposer and separate approver appoint dated committee members. The app accepts
  a respondent employee code. An eligible independent chair is assigned on filing.
  Only an assigned chair can add or remove eligible members. Both parties are
  excluded from committee review. Complainants see status and their own evidence.
  Review access requires a current assignment and active membership on each request.
  HR or administrator status alone gives no case contents. Hand over open cases
  to another eligible chair before expiry or revocation. Without one, case review
  can be blocked. Confirm an alternate reporting channel for unsupported cases.
- Test revocation, inactivity, conflicts, duplicate assignment, cross-case evidence
  IDs and browser role changes. Confirm no case content in general reports or
  audit payloads. Previously downloaded copies cannot be recalled by the app.
- The existing application cipher protects private text and PDF bytes. Relational
  IDs, status, dates and routing metadata remain queryable. PDF checks cover size
  and signature only. Review file safety, retention, evidence custody, membership,
  audience and approved templates with the designated owners before real use.
- No external delivery, scheduled email, regulatory filing or legal deadline engine.
  Reminders are initiated in the calendar. Review production volumes and response
  times because workspaces return full scoped lists and filter locally.
