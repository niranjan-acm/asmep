# ASMEP project memory

Recruitment checkpoint 2026-12-31 · HRMS Phase 4 · REC-014 owner verification pending

Documentation checkpoint DOC-002 through DOC-010 · Application checkpoint UI-006F-D

After owner approval, read the authorized handoff entries. Never inspect Git or run a command to resume automatically.

## Current handoff

### ASMEP-DOC-011B

- The root README now has a standalone Project tree section. The architecture
  overview and diagram were removed. The annotated tree remains unchanged.

### ASMEP-DOC-011A

- Restored the annotated project tree in the root README and retained the
  architecture diagram. Operations and Development rules were removed from
  the README. Dedicated guides and repository rules remain in place.

### ASMEP-DOC-011

- The [root README](../../README.md) now starts with module scope and local
  setup. Native installation, demo accounts, recovery and onboarding are
  expandable. The architecture guide remains the reference for module boundaries.
- Documentation only. Runtime checks and RBAC-005D remain pending.

### ASMEP-ARCH-001F

- [Backend module contracts](../ARCHITECTURE-CONTRACTS.md) documents lookup
  flows, registration, import rules, troubleshooting and verification.
- Static scan, seven checker tests, Ruff and three import contracts passed
  without linter exceptions. Owner reported FIX-007 rebase and push complete.
- Owner runtime and hook verification remain open. Next planned work is
  RBAC-005D legacy dependency review before the remaining master seeds.

### ASMEP-FIX-007

- Reconciled HRMS permissions, routes, model exports and both memory histories.
  Owner rebase completion and runtime verification remain pending.

### ASMEP-ARCH-001E

- Local architecture-policy hook runs backend/check_architecture.py on every
  commit with pre-commit enabled. Keep both architecture hooks enabled.
- Seven unit tests, source scan, Ruff and all three import contracts passed.
  Owner verification of the installed hook and application runtime is pending.
  GitHub Actions excluded by owner. Static analysis cannot cover all runtime code.

### ASMEP-ARCH-001C

- HRMS and PMG now use kernel contracts for the six audited call sites.
  Both FIX-006A exceptions are gone. Follow the strict rules in AGENTS.md
  and backend/AGENTS.md. Register providers in the owning app's ready method.
- Ruff and all three import contracts passed. Owner runtime verification
  and automated detection of dynamic import bypasses remain pending.

### ASMEP-ARCH-001B

- Owner requires strict module independence. Never add cross-module imports,
  dynamic module paths as workarounds or import-linter exceptions. Use kernel
  contracts for synchronous calls and domain events for asynchronous work.
- Audit and design complete. Implementation pending. Replace two direct and
  four dynamic HRMS/PMG call sites before removing both FIX-006A exceptions.
  Update both agent guides and enforce the rule in automated checks.

### ASMEP-FIX-006A

- Resolved the FIX-006 import check. Only the two HRMS exit imports of
  modules.pmg.interfaces have explicit exceptions in backend/.importlinter.
  All three contracts passed. Full commit hooks remain with the owner.
- RBAC-005D dependency review remains pending.

### ASMEP-FIX-006

- Payroll UP038 fixed. HRMS Ruff checks passed. Import-linter still blocks
  two exit management calls to the public PMG interface. Pending approval
  to inspect backend/.importlinter. No exit logic changed.
- RBAC-005C owner applied six level fixes. Repeat preview found zero eligible
  changes. RBAC-005D dependency review remains pending.

### ASMEP-RBAC-005C

- Owner reported 4 departments and 32 roles created, Attendance Management
  navigation updated and Django checks passed. Grade and designation seeds
  remain pending with 5 and 23 missing rows respectively.
- Preview reconcile_hr_masters with tenant, company and --dry-run before any
  writes. Review G08 vs L02, unowned ENG, ENG_MGR and HR_MGR, and level
  corrections for PIP_DES, ARCH, JR_ARCH, BIM_MODEL, HR_HEAD and HR_EXEC.
- Ruff passed. Owner database verification and repeat preview remain pending.
  See WORKLOG for opt-in flags and dependency limits.

ASMEP-RBAC-005B completed the Attendance Management manifest and command
changes. The attendance-shift-management code is stable. Earlier pending
manifest notes are superseded. Owner preview and tenant rollout remain open.

ASMEP-RBAC-005A found that the navigation seed derives parent codes from
labels. Keep the manifest unchanged until the seed can preserve the existing
attendance-shift-management key for Attendance Management. Frontend display
is already updated. A coordinated seed command and manifest edit is pending.

ASMEP-RBAC-005 added a tenant-scoped command for 34 reusable roles. Two
protected roles remain separate. See [owner preview](../GLOBAL-RBAC.md#organization-role-catalogue).
Attendance Management is the frontend label. Backend navigation manifest
review remains pending. No seed, dry run or database action was performed.

ASMEP-RBAC-004 expanded the department seed catalogue from 21 to 25 entries.
Executive Office, Business Head Team, PMC and Planning have no seeded parent.
Chennai location setup remains separate. No seed was run.

ASMEP-RBAC-003B expanded the seed catalogue to 93 designations. The 31 PDF
positions use 30 titles after standardizing the two senior structure drafting
labels. Owner review of existing name and level conflicts is pending. No seed
was run. Designation levels do not assign employee grades or permissions.

ASMEP-RBAC-003A supersedes the earlier recommendation to retain G01 through
G12 as defaults. ASMEP-RBAC-003A-01 sets the seed codes to CEO and L01 through
L05 with ranks 1 to 6. Earlier unpadded codes are historical.
No separate organization level master. Owner review of legacy grade conflicts
is pending, especially G08 and L02 sharing the name Manager. No seed was run.

ASMEP-RBAC-002B compared the HR seed source with the two organization PDFs.
Four titles match exactly, three have likely aliases and 24 need review.
Preserve G01 through G12 and shared access roles. Confirm the two senior
structure drafting labels before creating entries. No seed or database action.

ASMEP-RBAC-002 supersedes the title-based access catalog proposal below.
Owner decision: share access roles across designations. Keep job titles,
grades, departments and reporting lines independent of permissions.
Next inspect the HR master catalogue and creation service under fresh approval.
No seed execution, application edits or database checks.

ASMEP-RBAC-001 reviewed the organization chart, reporting table and navigation
seed. No application changes or database actions. Proposed next step is an
opt-in, tenant-scoped catalog of organizational titles without permission
grants or user assignments. Review the HR master seed first. See WORKLOG.

Read [project status](../PROJECT-STATUS.md), [roadmap](../PROJECT-ROADMAP.md)
and [acceptance checks](../TESTING-CHECKLIST.md) within the approved scope.
The latest application work connected HRMS dashboard actions and calendar
sources. Web TypeScript passed. Browser and live action verification remain open.

- Prioritize owner regression evidence after FIX-001 and Finance sign-off.
- Verify [dashboard](../DASHBOARD-INTEGRATION.md) permissions and actual data.
  Interview dates and Global security metrics remain unresolved.
- Preserve the [UI decisions](../UI-IMPLEMENTATION-TRACKER.md). UI-004 is on
  hold. Keep sidebar improvements and the partial rollback of UI-005B.
- See [module status](../MODULE-IMPLEMENTATION-TRACKER.md) for remaining work.

Use the [worklog](WORKLOG.md) for historical evidence. Propose exact paths,
commands, risks and memory changes before action. No earlier approval carries over.

## Historical handoffs through UI-006F-D

The notes below describe their own checkpoints. Earlier proposed next steps
and pending labels may have been superseded.

ASMEP-UI-006F-D connected HRMS dashboard actions and calendar sources.
Web TypeScript passed. No live actions executed. See WORKLOG for approval
scope, cross-month checks and remaining interview calendar integration.

ASMEP-UI-006F-C updated Global role counts, assignment expiry and audit
actor display. Web TypeScript passed. Live counts and browser behavior remain
unverified. See WORKLOG for the counting rules and verification limits.

ASMEP-UI-006F-B reviewed dashboard contracts and permissions. Next proposed
work is Global assignment count and expiry filtering. See WORKLOG for HRMS
action limits and remaining integration checks. No application changes.

ASMEP-UI-006F-A completed source inspection only. Prioritize company-scoped
leave data and assignment validity dates. Check endpoint contracts before
enabling direct actions. Global security counters remain unverified.
See WORKLOG for dependencies. No dashboard code changed in this phase.

ASMEP-UI-006E aligned the Global breadcrumb with the Role Management sidebar
label. Web TypeScript passed. Browser verification remains pending.

ASMEP-UI-006D compacted the Global dashboard. Missing summary counts show
zero with an availability message. Failed logins are still unverified.
Web TypeScript passed. Browser checks remain pending. See WORKLOG.

ASMEP-UI-006C added HRMS and Global dashboards and shortened the Global
sidebar label to Role Management. Web TypeScript passed. No browser or live
API verification. See WORKLOG for data limits and remaining integration work.

ASMEP-UI-006B completed a source review. Owner requests the Global parent
label "Role Management" without the suffix. Display-only change pending.
Preserve permission keys and routing. See WORKLOG for dashboard data limits.
No application edits or runtime checks in this phase.

ASMEP-UI-006A reviewed dashboard sources. Selecting Global should open the
Access Control Center. HRMS should open its own attendance and approvals
dashboard. Preserve header, sidebar and other modules. Next verify API response
fields and grants before wiring live metrics. See WORKLOG. No dashboard code yet.

UI-005B was partially rolled back at the owner's request. Keep the current
sidebar, menu and submenu styling. Header and main content use the earlier
styles again. Web TypeScript passed. Browser verification remains open.
Do not reapply the full UI-005B design. UI-004 remains on hold.

ASMEP-UI-005B applied branding changes to six stylesheets. Web TypeScript
passed. Browser checks for contrast, focus, text wrapping and mobile layout
remain pending. UI-004 stays on hold. See WORKLOG for the scope and limits.

ASMEP-UI-005 completed a read-only audit of eight stylesheets. The owner
rejected the UI-004 proposal. Keep header layout, breadcrumbs and module
switcher redesign on hold pending new direction. UI-005 styling changes
require separate approval. See WORKLOG for findings and verification limits.

ASMEP-UI-003 implemented sidebar search, desktop collapse and a mobile toggle.
Web TypeScript passed. Browser checks remain pending. See WORKLOG for behavior
and verification limits. Next proposed phase is UI-004 for header and breadcrumbs.

ASMEP-UI-002B implemented HRMS report aliases and sidebar navigation.
Web TypeScript passed. Next verify assigned and static menus in a browser,
including shared destinations, new tabs and unavailable entries. See WORKLOG.

ASMEP-UI-002A completed the static role and route review. Next proposed task
UI-002B covers HRMS report aliases, real sidebar links and unavailable items.
Preserve assignment filtering and explicit dashboard navigation. See WORKLOG
for the edit scope and verification limits. No application changes in UI-002A.

ASMEP-UI-001C completed the static layout and navigation review. This supersedes
the config inspection request below. Next prioritize the HRMS Reports & Analytics
fallback, valid sidebar links and unavailable destinations. See WORKLOG for counts,
design conflicts and runtime limits. No application files changed in this phase.

ASMEP-UI-001B · Navigation audit in progress. The menu config is
`frontend/apps/web/src/config/modules.config.js`. Its contents still need
approved inspection alongside the app shell, onboarding routes and UI references.
See WORKLOG for findings. No UI edits or runtime checks in this phase.
Keep both memory files current after each approved task, including remaining
work and verification limits. Preserve prior entries.

FIX-005 updates payment date filters and three HRMS Reports links.
See the [verification notes](../HRMS-FULL-AUDIT-002.md#fix-005).
Owner runtime tests, TypeScript and browser checks remain pending.

FIX-003 and FIX-004 supersede the payment correction and withdrawal notes below.
An independent approver can reject a pending payment with a reason. Pending
withdrawals block closure until HR decides. Monitor overdue access daily.
Owner runtime checks, scheduler setup and Finance acceptance remain open.
See the [audit update](../HRMS-FULL-AUDIT-002.md#fix-003-and-fix-004).

The owner reported 196 focused and 846 full HRMS passes for FIX-001.
[FIX-002](../HRMS-FULL-AUDIT-002.md#fix-002) shares monthly salary calculations
with final settlement. Ruff passed. Run focused and full backend checks in one
command. Verify comp-off posting, historical settlements and Finance totals.
Payment correction and departure scheduling remain open. Performance and
additional shift features remain deferred.

## Earlier FIX-001 handoff

FIX-001 adds payroll closure and leave encashment checks for settlement.
Ruff passed. Run the Exit, Leave and Payroll tests, then the full HRMS suite.
The previous 842 passes predate this change. See the [audit update](../HRMS-FULL-AUDIT-002.md#fix-001).
Next is final salary reconciliation under P1.3. Keep one command per stack.

## Earlier audit handoff

Read the [HRMS audit](../HRMS-FULL-AUDIT-002.md). The owner reported 140 Exit
passes and 842 HRMS passes, four skips and 110 warnings. Migration 0034, both
menu groups, clean repeat preview, schema, client and typechecks completed.
Start with ASMEP-HRMS-FIX-001 for zero-net payslips and reviewed leave cash.
Final salary, payment correction, closure policy and browser acceptance remain open.
Performance and additional shift work stay deferred. Keep one command per stack.

## Earlier Exit implementation handoff

Start with [Phase 11 owner verification](../HRMS-PHASE-11-EXIT.md#owner-verification).
Exit and settlement source and static checks are complete. Owner tests, migration
0034, scoped navigation, API refresh, role and browser checks remain open. Confirm
D08, cutoff scheduling and settlement rules. Keep one chained backend command and
one chained frontend command. Performance and attendance UI corrections remain deferred.

## Earlier exit audit handoff

Start with the [Phase 11 audit](../HRMS-IMPLEMENTATION-TRACKER.md#phase-11-exit-audit).
Plan separate resignation approval, effective offboarding and settlement.
Resolve D08 notice and approval rules, the existing employee offboard action and
payroll reconciliation first. Performance and attendance UI changes remain deferred.

The owner confirmed 83 engagement tests and 702 HRMS passes, migration 0033,
both navigation groups, a clean repeat preview, schema and frontend checks.
Browser, grants, workbook, concurrency, privacy and export acceptance remain open.
Keep one chained command per backend and frontend handoff.

## Earlier engagement implementation handoff

Start with [Phase 10 owner verification](../HRMS-PHASE-10-ENGAGEMENT.md#owner-verification).
Local source and static checks are complete. Run isolated tests, review the migration
and menu preview, verify role grants, refresh the API and check the browser.
Confirm D08 and workbook figures before real budgeting. Performance remains on hold.
Exit and Full and Final Settlement follows Engagement.

## Earlier engagement planning handoff

Start with the [Phase 10 audit](../HRMS-IMPLEMENTATION-TRACKER.md#phase-10-engagement-audit).
Plan the budget and event workflow under Employee Engagement. Confirm D08 budget
rules before implementation. Performance remains on hold. Exit and Full and Final
Settlement follows Engagement.

The owner reported Phase 9 technical checks passed, including migration 0032,
619 HRMS passes, navigation, schema, client generation and both typechecks.
Browser, live role, confidential access, document and D08 acceptance remain open.

## Historical compliance handoff

Use the [Phase 9 owner checklist](../HRMS-PHASE-9-COMPLIANCE.md#owner-verification).
Local static checks passed. Migration 0032, tests, scoped seed, API generation,
role verification, D08 and browser checks remain open. Performance is on hold.
Next are Employee Engagement, then Exit and Full and Final Settlement.

## Earlier payroll handoff

The owner has since verified 0031, payroll tests, navigation and API generation.
See the work log for evidence and outstanding acceptance.

Start with [Phase 7 owner verification](../HRMS-PHASE-7-PAYROLL.md#owner-verification).
Review 0031, run isolated payroll and HRMS tests, validate schema and preview payroll navigation.
Keep real processing disabled until leave acceptance and D06 and D07 sign-off.

Verify DD-MM-YYYY controls, historical date limits, documents and the HR-only /hrms/shifts route.
See the latest [work log](WORKLOG.md) for test limits. Leave navigation rollout remains open.

Recruitment and onboarding are implemented locally through REC-014. See the
ASMEP-REC-015-FULL entry in [WORKLOG.md](WORKLOG.md) for the workflow and evidence.
The owner reported strict schema validation exit 0 after API-002 and successful
client generation. Confirm the input schema was regenerated before relying on new routes.

Continue [Leave Management verification](../HRMS-PHASE-6-LEAVE.md#owner-rollout).
Owner confirmed 0030 applied and 28 leave tests passed. Preview the revised leave-only seed.
Verify three leave masters under Core Master Setup, 18 operational entries under Leave
Management, inherited permissions, browser flows and the regenerated API contract.
Confirm HR rules and reconcile balances before posting credits, deductions or closing.
Monthly allocation and comp-off expiry are HR-run. Payroll follows Phase 6 acceptance.
The owner deferred attendance UI corrections. Retain [attendance rollout](../HRMS-PHASE-5-ATTENDANCE.md#sidebar-rollout)
and verification notes for follow-up.
Use Attendance Dashboard for unlinked administrators and Mobile Punch for linked employees.
The owner applied 0029 and reported 523 HRMS tests passed, four skipped and
110 JWT warnings before the schema edits. See [WORKLOG.md](WORKLOG.md).
Continue [Phase 5 verification](../HRMS-PHASE-5-ATTENDANCE.md#owner-verification-before-rollout)
with permissions, browser checks, device bridges and payroll reconciliation.
Legacy biometric keys now require X-Device-Tenant. Confirm bridge compatibility before deployment.
Use Attendance Dashboard for HR controls. Shift assignment is optional.
Shift management remains deferred.

**Phase 4 rollout** remains open. Resume with the
[REC-009 through REC-014 checks](../HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-010-through-rec-014).
Verify migrations 0024 through 0028, pytest, navigation, grants, schema and UI.
Keep the same HRMS_PRIVATE_KEY for all protected data.
The owner demonstrated REC-007 draft conversion with a reserved opening and the REC-008
restricted dashboard. Other [owner checks](../DEVELOPMENT-RESUME.md#verification-state)
remain open. Pending employees have no regular workforce login.

REC-009A mapped the four-page employee information form. REC-009B through K implemented
12 portal sections with restricted saves, existing records, encrypted drafts and progress.
REC-010 through REC-014 add joining documents, one EPF Form, separate ESIC Form,
declaration, corrections, verification after submission, actual joining, appointment
and regular employee activation. Statutory review copies need HR validation.
Private storage migration remains deferred.

### Earlier operations handoffs

The HRMS next steps below are historical. Use the current handoff above.

OPS-003 adds a [standalone SQLite restore](../BACKUP-RESTORE.md#standalone-restore).
The owner reported successful OPS-002 backup verification for 582 files including
2 media files. This supersedes the earlier pending backup note. A real restore drill
remains open. Transfer scripts/restore-full.sh separately with that archive and sidecar.
Continue HRMS at ASMEP-REC-007A-2.

OPS-002 adds an owner-run [full SQLite backup](../BACKUP-RESTORE.md#one-command-sqlite-backup)
via `make backup`. The owner confirmed backend/db.sqlite3. Preserve the private archive,
checksum and separate passphrase. Verify a real backup and a clean restore before moving.
The next HRMS task remains REC-007A-2.

Read [development resume](../DEVELOPMENT-RESUME.md) for the cross-machine checkpoint.
OPS-001C through K added installation, source packaging and deployment tooling. Owner
backup, restore drill, image builds and live verification remain pending.

Next is ASMEP-REC-007A-2, an employee model, document storage and onboarding gap review.
The owner wants final background and reference checks after employee document submission.
Current hiring still requires checks before conversion. Do not treat the proposed change
as implemented. Review EPF Form 11 alongside Form 2. Keep private storage migration deferred.

### Verification updates for the historical entries below

The owner confirmed the manual vacancy UI, candidate parser checks, interviews and
all three CTC methods including finalization. CTC migrations 0019 and 0020 were applied
on the source machine. The revised offer reached Accepted with signed evidence and both
checks in the owner UI. See the worklog for run counts and unverified scenarios.

## ASMEP-REC-006C | Offer letters

Local changes cover offer management through REC-006C-11. See the Phase 4 owner verification
section before rollout. Review migration 0021, legacy Offered applications, template branding,
salary allocation, runtime dependencies and grants. Mail stays disabled by default.

## ASMEP-REC-006B | CTC configuration and proposals

B6 through B10 implemented locally. CTC Configuration uses company versions and location tax
bands. CTC Calculation and Selected Candidates share the proposal workflow. Review migrations
0019 and 0020, menu grants, schema, runtime tests and browser behavior before rollout.
TDS is an estimate entered by HR. Confirm rates before use. Offer release and payroll remain separate.

## ASMEP-REC-005 | Application tracking and interviews

REC-005A-K implemented locally. See [owner verification](../HRMS-PHASE-4-RECRUITMENT.md#rec-005-owner-verification).
HR selection precedes offered. Interview waivers require a reason. Invitation tracking is manual.
Review migration 0018, menu grants, assigned feedback and PostgreSQL concurrency before rollout.

## ASMEP-REC-004 | Candidate management and resume review

REC-004A-J implemented locally. See [owner verification](../HRMS-PHASE-4-RECRUITMENT.md#rec-004-owner-verification).
Keep OCR and external extraction disabled. Saved resume versions use tenant database storage.
Confirm runtime, schema, browser and privacy checks before rollout. REC-005 covers applications
and interviews.

## ASMEP-REC-003 | Manual vacancy management

Implementation and Ruff checks complete locally. See [owner verification](../HRMS-PHASE-4-RECRUITMENT.md#rec-003-owner-verification)
for migration 0016, navigation, role checks, PostgreSQL tests, API generation, typechecks and UI.
Owner reported 40 tests passed, one PostgreSQL concurrency test skipped, typechecks and UI review. Keep manual vacancy creation and draft hiring.

## ASMEP-REC-001D | Phase 4 recruitment and onboarding

[Design](../HRMS-PHASE-4-RECRUITMENT.md) and [delivery tracker](../HRMS-RECRUITMENT-TRACKER.md)
record the planning baseline. The owner deferred the detailed EMP-045A audit.
HR creates vacancies manually without requisition or approval. Keep single-company auto-selection,
capacity checks, restricted vacancy visibility and draft-only employee conversion in scope.
Support manual entry and HR-reviewed text PDF or DOCX auto-fill. No OCR or external AI calls.

- [x] REC-002 master patterns reviewed and local recruitment source and interview type changes added.
- [x] Owner reported migration 0015, 26 passing tests, typechecks and REC-002 UI review.
- [ ] Keep Finance, HR and privacy decisions in the Phase 4 guide open until confirmed.

## ASMEP-EMP-044K | Phase 3 Group 4

Employee Excel import is implemented locally. Owner UI checks covered four modes,
invalid and duplicate rows, cancellation and history. See the
[import guide](../HRMS-EMPLOYEE-IMPORT.md#remaining-checks) for remaining checks.

- [x] ASMEP-EMP-044K-4 owner-run import suite passed with 257 tests in 36.61 seconds.
- [ ] Review 54 PyJWT key-length warnings in the test environment.
- [ ] Resume deferred EMP-045A when requested. Legacy reconciliation remains open.
- [ ] Confirm remaining field mappings and frontend typecheck exit status.
- [ ] Revisit visual checks when requested. Keep legacy reconciliation and rollout open.

## ASMEP-EMP-034 | Phase 3 Group 3

The owner reported HRMS 0011 and 0012 applied. Profile APIs, directory and review workflow
are local. [Rollout guide](../HRMS-PHASE-3-EMPLOYEE.md) covers 0013, optional language seed
and staging UAT. Next development batch is 3M Excel import.

## ASMEP-EMP-033 | Phase 3 Group 2

Local 3F through 3I work passed 110 isolated HRMS tests and a synthetic upgrade.
Read the [rollout notes](../HRMS-PHASE-3-EMPLOYEE.md) before applying 0011 and 0012.
Owner key setup and deployment pending. Next development batch is 3J.

## ASMEP-EMP-032 | Phase 3 Group 1

See the [employee handoff](../HRMS-PHASE-3-EMPLOYEE.md). Owner reported HRMS 0010 applied successfully.
Owner confirmed cryptography 51.0.1 and migration 0010. All 103 isolated HRMS tests passed.
Deployment key configuration remains unverified. Next is 3F including the approved
employee_bankdetail rename. No backfill was performed by the agent.

## ASMEP-SEED-024 | 2026-12-19

The company seed now includes 15 tenant relationships and 64 skills across eight categories.
For individual lists use --master relationships or --master skills with --tenant.
Mumbai Office (MUM) is optional and requires --company and --master branches with --tenant.
Confirm the branch before applying. It starts with the head office flag off.
Preview each selection with --dry-run and review any conflicts before owner rollout.

## ASMEP-SEED-023 | 2026-12-19

The HR catalogue is ready for owner preview. From backend, run
`python manage.py seed_hr_masters --tenant TENANT_UUID --company COMPANY_UUID --dry-run`.
Check the company ID and conflicts before repeating without `--dry-run`.
Use `--master grades` for grades alone. Other choices include departments, designations,
qualifications, document-types, employee-statuses and employment-types.
Without company or master the original 11 defaults remain the only targets.
Review proposed grade labels through Grades with authorized edit access. No live seed was run.

## HRMS navigation

The four submenu moves are implemented in source. Preview the tenant navigation seed and review inherited action counts before applying. Existing direct grants remain attached to their menu IDs.

## Phase 2 masters

- [x] Batches A to G cover 13 masters. See the [tracker](../HRMS-IMPLEMENTATION-TRACKER.md) and [rollout guide](../HRMS-PHASE-2-MASTERS.md). Earlier Company review remains in the [initial report](../PHASE-2-ORGANIZATION.md).
- [x] Isolated kernel and module tests passed, including migrations through HRMS 0009. All 13 master screens exercised in offline Chrome.
- [ ] Next, owner to rehearse migrations on authorized staging, update tenant navigation, review role grants, approve optional defaults and map legacy branches. No live changes made.
- [ ] Phase 3 employee data expansion remains pending.

## User session visibility

- [x] Users shows signed-in and signed-out badges, a session filter and counts across matching users. Open sessions indicate login state, not recent activity.
- [ ] Verify counts after login and sign-out with approved test accounts.

## Phase 1.4 RBAC validation

- [x] Isolated module and kernel tests passed with 84 tests. Eight offline browser access scenarios passed. Targeted Ruff, Django, migration state, web TypeScript and in-memory build passed.
- [ ] Deployment checks remain separate. Verify production-like database behavior, live login flows and signing configuration only with explicit authorization. The initial test settings produced a short JWT key warning. Later isolated runs used an ephemeral test key.
- Phase 2 gap analysis completed. See the Phase 2.1 entry above.

## Phase 1.3.1 User management

- [x] Global > Users supports account creation and per-user actions. Use Manage Roles to assign a default for a standalone account. Linking an available employee grants the Employee baseline.
- [ ] Next, verify account creation, employee linking, default login, password reset, deactivation and tenant boundaries in an approved isolated database. No migration is required.

## Phase 1.3 Global management

- [x] Implemented the [Global management UI and admin API](../GLOBAL-MANAGEMENT.md) in source. Static checks and offline UI exercises passed.
- [ ] Next, use an approved isolated test database to run the role session tests and full checks. Verify live access, switching, session revocation and audit history with test accounts.


## Resume here

- [x] ASMEP-REC-007A-2 through REC-009A-2. See the [work log](WORKLOG.md) for verification limits.
- [ ] Verify REC-009 locally and on the target before planning REC-010.
- [ ] Verify offer migrations, tests and PDF layout on the target machine.
- [ ] Review deployment and backup instructions before transferring live data.

### Earlier checkpoints

- [x] ASMEP-PROFILE-008. My Profile uses one panel, a compact photo strip and side-by-side details on desktop. Save Changes stays inside the contact form.

- [x] ASMEP-COMPACT-007. Compact density applies to My Profile only. Other screens retain their current spacing pending owner review.

- [x] ASMEP-LAYOUT-006. All authenticated routes share the portal shell. Profile and password retain the selected module. Check live user flows after deployment.

- [x] ASMEP-PROFILE-005. Web headers share the profile dropdown. The my-roles API supplies tenant-scoped scope_code and scope_label. Check real role switching after both services reload.

- [x] ASMEP-RBAC-004 shared role model, session switching, scoped permissions, admin APIs, navigation and React switcher implemented in source. See the [rollout guide](../GLOBAL-RBAC.md).
- [ ] Owner verification is pending. Rehearse migrations, review former HRMS grants and existing account access, run isolated tests and verify two browser logins before tenant activation. Activation is separate from seeding.

- [x] ASMEP-UI-001. Authenticated home displays the [portal dashboard](../../frontend/apps/web/src/components/AppLayout.tsx). Set `VITE_PREVIEW_AS_ROLE=true` only for a demo build. See the [work log](WORKLOG.md) for coverage and limitations.

- [x] 2026-12-18 · [Technology stack](../TECH-STACK.md) reviewed against source and configuration. Refresh after dependency or infrastructure changes.

- [x] Phase 1.1 (ASMEP-RBAC-001) [schema and access integration](../HRMS-PHASE-1-ACCESS.md). Three navigation models, six additional columns, grant and audit integration, regression tests written and static checks passed.
- [ ] Phase 1.1 deployment verification requires separate authorization. Check Django migration state, run tests in an isolated test environment and verify applied columns before marking the database complete. The one-time Codex approval does not carry forward.

**Next HRMS task** — Phase 2 master data. Compare existing Company, Department, Designation and Location against the [gap analysis](../HRMS-DATABASE-GAP-ANALYSIS.md). Start with branch ownership, company codes and a migration plan preserving current IDs. Check the PMG interface before project integration.

- [x] Phase 1 [permission matrix and operator walkthrough](../HRMS-PHASE-1-ACCESS.md), scoped roles, dashboard, recovery, protected downloads and API tests.
- [ ] Review D02 with HR and security before production. Broad roles remain additive. Check private storage configuration and exercise the UI with test accounts.
- [ ] Introduce branch and project authorization only after authoritative assignments exist. Keep unsupported scopes closed. Add execution and download checks to future exports.
- [ ] Add the remaining masters, scoped uniqueness, protected references, audit, APIs, UI and migration tests.

## Delivery tracker

The tracker measures work against [the v1.4 implementation plan](../HRMS-IMPLEMENTATION-PLAN.md). Existing HRMS features are recorded in the [gap analysis](../HRMS-DATABASE-GAP-ANALYSIS.md). Reuse that comparison and update changed areas as work proceeds.

| Phase | State | Deliverable |
|---|---|---|
| 0 | Analysis complete | Field mapping, workflow acceptance, migration and rollback plan |
| 1 | Implemented locally | Super Admin and scoped access |
| 2 | Implemented locally | Company, branch and HR masters, PMG integration |
| 3 | Implemented locally | Employee profiles, history, documents, protected identifiers and Excel import |
| 4 | Implemented through REC-014, static review complete, rollout checks open | [Recruitment, offers and onboarding](../HRMS-RECRUITMENT-TRACKER.md) |
| 5 | Implemented locally, owner verification pending | [Attendance Management](../HRMS-PHASE-5-ATTENDANCE.md) without mandatory shifts |
| 6 | Local implementation, owner checks pending | [Leave policies, ledger and attendance reconciliation](../HRMS-PHASE-6-LEAVE.md) |
| 7 | Owner technical checks reported, acceptance pending | [Payroll and payment reconciliation](../HRMS-PHASE-7-PAYROLL.md) |
| 8 | On hold | Performance, reviews and increments |
| 9 | Owner technical checks passed, acceptance open | [Policies, compliance and restricted cases](../HRMS-PHASE-9-COMPLIANCE.md) |
| 10 | Owner technical checks passed, acceptance open | [Employee Engagement](../HRMS-PHASE-10-ENGAGEMENT.md) |
| 11 | Source audit complete, planning next | [Exit, clearance and settlement](../HRMS-IMPLEMENTATION-TRACKER.md#phase-11-exit-audit) |
| 12 | Pending | Reports and controlled exports |

## Open decisions and dependencies

Use the [decision register](../HRMS-IMPLEMENTATION-PLAN.md#decision-register) for owners and timing. Record confirmed outcomes in the log.

- D01–D02. UUID retention is proposed. Confirm role permissions, expiry and delegated approval scope.
- D03–D05. Review the ten supporting schemas, employee code format, private data requirements, direct hires and offer release order.
- D06–D08. Resolve conflicting attendance effective dates, leave rules, payroll formulas and later module policies before enabling them.
- Before backfill, validate a sanitized staging snapshot, migration graph and recovery procedure. No production data has been inspected.

## Update routine

Only within an approved plan, update the date, active work, remaining checklist and exact next action. Add new workstreams here as needed. Append a dated entry to the log with changed paths, decisions, checks and any blocker. If interrupted, record partial progress and unverified steps. Keep historical entries intact and add corrections as new entries.

## Response style

Give the owner one copyable command block for backend work and one for frontend
work, with sequential steps chained using `&&` to stop on failure. Keep any
required review or approval before the dependent operation.

Use concise Hinglish in chat and English for code and repository files. Keep paragraphs short, use clear spacing and prefer bullets or tables for lists. Avoid em dashes. All agents and sub-agents follow the [shared response rules](../../AGENTS.md#response-style).
