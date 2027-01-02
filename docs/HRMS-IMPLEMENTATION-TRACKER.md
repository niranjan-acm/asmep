# HRMS implementation tracker

## Current handoff, 2 January 2027

[HRMS audit 002](HRMS-FULL-AUDIT-002.md) supersedes the pending verification notes below.

- [x] Owner reported 140 Exit passes and 842 HRMS passes, four skips and 110 warnings.
- [x] Migration 0034, navigation, repeat preview, strict schema, client and TypeScript checks.
- [x] ASMEP-HRMS-FIX-001 source, regression tests and Ruff checks for P1.1 and P1.2.
- [x] Owner reported FIX-001 verification with 196 focused and 846 full HRMS passes.
- [x] FIX-002 source, regression tests and Ruff checks for P1.3.
- [ ] Verify FIX-002 runtime, historical payments and Finance comparisons.
- [x] FIX-003 implemented independent rejection of pending payments and replacement coverage.
- [x] FIX-004 blocks closure during withdrawal review and permits decisions after cutoff.
- [x] FIX-005 filters payment exports by paid date and maps report destinations.
- [x] UI-002B fixed static report aliases. UI-006C through UI-006F-D added dashboards and actions.
- [x] HRMS Ruff checks passed through FIX-005. Web TypeScript passed through UI-006F-D.
- [ ] Verify corrections, withdrawal decisions, scheduler monitoring and report totals.
- [ ] Verify [dashboard actions](DASHBOARD-INTEGRATION.md) and [release checks](TESTING-CHECKLIST.md).
- [ ] Verify report destinations, D08, grants, browser, exports and concurrency.

## Earlier Exit implementation handoff, 2 January 2027

[Phase 11 implementation](HRMS-PHASE-11-EXIT.md) covers EXIT-002 through EXIT-007.
EXIT-008 has test source and passing static checks. Owner verification remains open.

- [x] Nine masters, 33 operational screens and scoped seed support.
- [x] Separate case decisions, effective closure, settlement and reconciliation.
- [ ] Run exit and HRMS tests, schema generation, migration 0034 and scoped seed.
- [ ] Refresh the client and verify browser workflows, grants, session closure and exports.
- [ ] Validate D08, payroll comparisons, scheduling and PostgreSQL concurrency.

## Earlier Phase 10 verification, 2 January 2027

Phase 10 owner verification covered 83 targeted passes and 702 full HRMS passes,
0033 applied, scoped navigation and clean repeat preview, strict schema generation,
API client generation and both typechecks. Browser, role, concurrency, workbook,
privacy and export checks remain open. Performance stays on hold.

## Phase 11 exit audit

ASMEP-EXIT-001-AUDIT-FULL examined the authorized guides, design mapping, file
inventory, keyword matches, PMG public interface, kernel permissions, navigation
and route configuration. No runtime, tenant data or legal rules were verified.

### Existing behavior

- The manifest lists Resignation, Notice Period, Handover, Clearance and Final
  Settlement under Exit Management. No dedicated exit destinations were found in
  the inspected web mapping. Preserve labels, IDs and direct grants when connecting
  screens. Confirm actual tenant navigation separately.
- Employee has notice_period_days and date_of_leaving. Employees.tsx posts directly
  to employees/{id}/offboard/. The kernel maps offboard to edit. Employee service
  checks active profiles, joining date and direct reports, records status and date,
  audits and publishes hrms.employee.offboarded.v1. The HRMS guide documents
  pending leave cancellation and login disabling. Existing tests cover direct
  reports and login deactivation. Inspect the full transaction before changes.
- Attendance and payroll use leaving dates. Payroll requires a full-month attendance
  lock. Leave encashment needs explicit payroll selection. Loan recovery posts at
  payroll closing. Reconcile posted and pending sources before computing settlement.
  CTC gratuity is a cost estimate. Exit entitlement requires separate approved rules.
- PMG exposes employee_project_options, project_matches, project_exists and
  project_labels. Use IDs through the public interface. No ownership transfer
  operation was found there. Track handover evidence and recipient acceptance
  separately. Prior-employer relieving evidence does not issue a new letter.

### Proposed scope

The [database gap analysis](HRMS-DATABASE-GAP-ANALYSIS.md) maps ten target records.
These are design targets. Confirm additional evidence, payment and interview
storage during planning. No dedicated implementation surfaced in the scoped scan.

| Work | Records and behavior |
|---|---|
| EXIT-002 | Core Master Setup for separation reasons and exit checklist templates. Confirm notice rules, clearance ownership, waivers and settlement signatories under D08. |
| EXIT-003 | Employee resignation or HR-initiated separation and exit approval history. Record requested, expected and approved dates. Support return, withdrawal, extension and waiver. |
| EXIT-004 | Employee exit checklist, handover and clearance. Assign tasks, evidence and acceptance to project recipients, department, IT, assets, admin and Finance. Restrict interview notes to authorized HR. |
| EXIT-005 | Effective offboarding. Route legacy actions through the same final checks. Reassign reports, reconcile leave and revoke access at the authorized time. Handle retries and cancellation of scheduled actions. |
| EXIT-006 | Final settlement and component snapshots. Reconcile salary, attendance, leave, recoveries and prior payments. Allow only one current approved version. Separate preparation, authorization and payment recording. |
| EXIT-007 | Versioned exit documents, no dues, relieving and experience letters, controlled retrieval and reports. Keep settlement processing available to authorized HR and Finance after login closure. |
| EXIT-008 | Service and API tests, scoped seed preview, role checks, schema, frontend and browser verification. Test simultaneous decisions on PostgreSQL. |

Proposed API groups cover cases, decisions, tasks, handovers, clearances, interviews,
settlements, payments, documents and reports. Employees see their own permitted
records, managers their assigned decisions, recipients their assigned tasks and
Finance the authorized amounts. Keep interview text out of general reports.

Calculate a draft from unpaid eligible earnings and approved benefits, less approved
recoveries and deductions. Track each source once across payroll and settlement.
Exclude already settled amounts. Route negative balances to review. Block approval
on stale snapshots or unresolved mandatory clearance. Confirm the mid-month cutoff,
notice-day convention, leave rates, gratuity eligibility and authority with the
owners before enabling calculations. No statutory formula was validated here.

Test future departure without early login closure, withdrawal, duplicate active
cases, unassigned reports, denied cross-company access, missing equipment, paid
encashment, recovered installments, repeated payment references, changed inputs
after approval and private document access. Confirm former-user sessions stop at
the approved cutoff even when payment is pending.

## Earlier Phase 10 implementation handoff, 2 January 2027

[Phase 10 Employee Engagement](HRMS-PHASE-10-ENGAGEMENT.md) has local source and
passing static checks. Owner testing and business acceptance remain open.

- [x] Five Core Master Setup screens, 22 operational routes and scoped navigation.
- [x] Budget versions, monthly allocations, events, expenses and 15 report projections.
- [x] Announcements, opt-in celebrations, recognition, appreciation, surveys, suggestions and welfare.
- [ ] Verify 0033, isolated tests, strict schema, navigation preview, grants and client generation.
- [ ] Confirm D08, workbook totals, privacy, concurrent approvals, PDF output and browser flows.
- [ ] Continue to Exit and Full and Final Settlement after engagement. Keep performance on hold.

## Earlier handoff, 1 January 2027

The owner confirmed 54 compliance tests and 619 HRMS passes, four skips and
110 warnings. Migration 0032, both scoped navigation groups, the clean repeat
preview, schema, client generation and both TypeScript checks passed. Phase 9
browser, role, confidentiality, PDF, spreadsheet and D08 acceptance remain open.

## Phase 10 engagement audit

ASMEP-ENG-001-AUDIT-FULL reviewed the implementation plan, database gap analysis,
scoped source search, navigation, access rules and route mappings. The workbook
was referenced through its documented summary. Live tenant state was not inspected.
The seed manifest lists Events, Annual Budgets, Expenses and Engagement Calendar.
No corresponding web destinations, dedicated HRMS models, endpoints, tests or
engagement-only seed mode were identified. Audit events and interview feedback
serve other workflows. The route resolver falls back to the home path.

| Proposed work | Deliverable and acceptance |
|---|---|
| ENG-002 | Confirm the financial year, cost assumptions, contingency, approval roles, overspend and revision rules with HR and management under D08. |
| ENG-003 | Add Engagement Category Master under Core Master Setup. Keep the four existing labels and IDs. Plan scoped navigation, grants and tenant boundaries. |
| ENG-004 | Version annual budgets, lines and monthly allocations. Reconcile line and annual totals before approval. Preserve approved versions and spending history. |
| ENG-005 | Link calendar events to approved lines. Support organizers, registration, attendance and event feedback. Prevent duplicate participation. |
| ENG-006 | Record expenses, private invoice evidence, independent decisions and payment references. Check remaining amounts and prevent duplicate approvals. |
| ENG-007 | Show approved budgets, actuals, balances and participation. Test tenant isolation, scoped access, concurrent approvals, year boundaries, exports and browser flows. |

The eight design records are category, budget, budget line, monthly phasing, event,
participant, expense and approval history. Use the [gap analysis](HRMS-DATABASE-GAP-ANALYSIS.md)
for the field list. Proposed API groups mirror these workflows. Keep participant
access separate from finance data. Event attendance must not change payroll attendance.
Review grants and regenerate the API contract with the owner after implementation.

Announcements, circulars, birthdays, work anniversaries, rewards, appreciation,
surveys, polls, general feedback, suggestions and welfare are optional proposals.
Confirm scope and privacy before including them. Keep performance on hold.
Next is ASMEP-ENG-FULL-PLAN, then implementation after approval. Exit and Full
and Final Settlement follows Engagement.

## Earlier compliance handoff, 1 January 2027

[Phase 9 compliance](HRMS-PHASE-9-COMPLIANCE.md) has local source and static checks.
The owner must verify 0032, run the tests, review grants and navigation, regenerate
the API and check browser workflows. D08 remains open. Performance is on hold.
Employee Engagement follows compliance, then Exit and Full and Final Settlement.

The owner confirmed payroll migration 0031, scoped seed, clean preview, API generation,
24 payroll tests and 565 passing HRMS tests before Phase 9. Four tests skipped.
Finance, browser and payment acceptance remain open.

## Earlier payroll handoff, 1 January 2027

[Phase 7 payroll](HRMS-PHASE-7-PAYROLL.md) has local source and static checks.
Review migration 0031 and run isolated tests before seeding or activating menus.
Finance approval, D06 and D07, browser verification and payment reconciliation remain open.
The owner confirmed HRMS migration 0030 and 548 passing tests before Phase 7.

## Historical handoff, 31 December 2026

Phase 4 is implemented through REC-014 with rollout checks pending.
[Phase 5 attendance](HRMS-PHASE-5-ATTENDANCE.md) has local implementation and static checks.
The owner reported 0029 and attendance tests passed. Attendance UI corrections are deferred.
No shift assignment is required. [Phase 6 leave](HRMS-PHASE-6-LEAVE.md) is implemented locally.
Review 0030, isolated tests, grants, schema generation, leave navigation and browser acceptance.
Review monthly processing and historical carry before activating policies. Payroll follows acceptance.

## Historical handoff, 26 December 2026

Phase 2 masters and Phase 3 employee workflows including Excel import are implemented
locally. Phase 4 includes recruitment through offer verification. Continue with
[REC-007A-2](DEVELOPMENT-RESUME.md). See the [recruitment tracker](HRMS-RECRUITMENT-TRACKER.md)
for verification limits and the revised onboarding plan.

## Historical Phase 2 checkpoint

19 December 2026 · Phase 2 · ASMEP-ORG-021

[Implementation plan](HRMS-IMPLEMENTATION-PLAN.md) · [Rollout and verification](HRMS-PHASE-2-MASTERS.md) · [Phase 0 inventory](HRMS-DATABASE-GAP-ANALYSIS.md)

All 13 rows have a local model, management API, screen, menu action mapping and automated API coverage. Existing names below are physical database names. Django foreign keys use an _id column. Each row has a tenant, UUID, active flag, timestamps and nullable creator and modifier references. Historical actor IDs remain unknown where no evidence exists.

| Design target | Physical table | Model and field mapping | Deployment |
| --- | --- | --- | --- |
| company_master | hrms_company | Company keeps name, legal_name and address for display, registered name and registered address. Added company_code, cin, gstin, pan, tan, website, logo and incorporation_date in 0007. | Verify identifiers |
| branch_master | branch_master | Branch adds company, branch_code, branch_name, address, city, state, country, postal_code, email, phone, branch_head and is_head_office. | Map employee branches |
| department_master | hrms_department | Department keeps code, name, parent, head and company. Adds description and protected parent. | Review old hierarchies |
| designation_master | hrms_designation | Designation keeps name and level. Adds company, designation_code and description. | Map legacy company and codes |
| grade_master | grade_master | Grade adds company, grade_code, grade_name, grade_level and description. | Review HR values |
| employment_type_master | employment_type_master | EmploymentType adds type_code, type_name and description. | Optional defaults |
| employee_status_master | employee_status_master | EmployeeStatus adds status_code, status_name, is_terminal and description. | Confirm lifecycle rules |
| project_master | pmg_project | Project keeps code, name, dates and status. Adds company_id, branch_id, client_name, project_manager_id, expected_end_date and actual_end_date. | Map legacy links and end_date |
| work_location_master | hrms_location | Location keeps company, name, address and regional fields. Adds branch, project_id, location_code, location_type, latitude, longitude, geofence_radius, geofence_enabled and timezone. | Map legacy sites |
| document_type_master | document_type_master | DocumentType adds document_code, document_name, category, is_mandatory, requires_verification, requires_expiry_date, allowed_file_types, max_file_size_mb and description. | Confirm document policy |
| relationship_master | relationship_master | Relationship adds relationship_code, relationship_name and description. | Review HR values |
| qualification_master | qualification_master | Qualification adds qualification_code, qualification_name, qualification_level and description. | Review HR values |
| skill_master | skill_master | Skill adds skill_code, skill_name, skill_category and description. | Review HR values |

## Next work

- Validate migration and navigation on an approved staging copy. Check existing codes and duplicate or missing links before any backfill.
- Get HR approval for identifiers, values, project date meanings and employee mappings. No employee status or type conversion has been performed.
- Phase 3 covers the employee master and supporting records. Phase 5 owns attendance enforcement and calendar policy.

## Phase 3 Group 1 | 21 December 2026

[Employee profile plan and rollout](HRMS-PHASE-3-EMPLOYEE.md). Batches 3A to 3E have local
models and service checks in HRMS 0010. Owner reported migration 0010 applied. All 103 isolated HRMS tests passed including nominee encryption. Deployment key configuration remains unverified.
API, UI and import follow in later batches.

## Phase 3 Group 2 | 21 December 2026

3F through 3I models and services implemented locally. [Migration and key handoff](HRMS-PHASE-3-EMPLOYEE.md).
HRMS 0011 and 0012 pending owner deployment. Next is 3J APIs and role checks.

## Phase 3 Group 3 | 21 December 2026

3J through 3L implemented locally. Owner confirmed 0011 and 0012. Migration 0013 and staging UAT
are pending. See [Group 3 rollout and access](HRMS-PHASE-3-EMPLOYEE.md). Next is Excel import.

## Phase 3 Group 4 | 24 December 2026

- [x] 3M local Excel template, validation, confirmation, cancellation and history.
- [x] Owner exercised all four modes and checked batch outcomes.
- [x] Owner-run employee import regression passed with 257 tests and 54 JWT warnings in 36.61 seconds.
- [ ] Review the test signing key and finish the [remaining import checks](HRMS-EMPLOYEE-IMPORT.md#remaining-checks).
- [ ] Verify deployment prerequisites, legacy reconciliation and 3N staging sign-off.

## Phase 4 | Recruitment and onboarding | 24 December 2026

- [x] REC-001D documented the [Phase 4 baseline](HRMS-PHASE-4-RECRUITMENT.md).
- [x] REC-002 added recruitment source and interview type models, API routes, seeds and web definitions.
- [x] Owner reported REC-002 migration 0015, 26 passing tests, typechecks and UI review.
- [x] REC-003 added manual vacancies, employee visibility, history and draft-only hiring.
- [ ] Complete [REC-003 owner checks](HRMS-PHASE-4-RECRUITMENT.md#rec-003-owner-verification) and verify the refreshed contract and client.
- [ ] Follow the [recruitment tracker](HRMS-RECRUITMENT-TRACKER.md) for delivery and verification.
- [ ] Resolve offer sequencing, privacy, compensation and checklist decisions before dependent features.
- Phase 3 rollout checks remain open. Phase 4 planning does not close those checks.

- [x] REC-004A-J implemented candidate entry, local resume suggestions, review and private versions.
- [ ] Run [REC-004 owner verification](HRMS-PHASE-4-RECRUITMENT.md#rec-004-owner-verification) before rollout.

- [x] REC-005A-K added job application stages, scheduling, individual feedback and invitation history.
- [ ] Complete [REC-005 owner checks](HRMS-PHASE-4-RECRUITMENT.md#rec-005-owner-verification).
