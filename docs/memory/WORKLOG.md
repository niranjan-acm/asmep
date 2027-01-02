# ASMEP work log

Append entries in chronological order. See [current work and remaining tasks](README.md).

## 2026-12-17 · HRMS Phase 0

- Compared the local Django models with 147 specified tables and 1,413 field specification rows. Identified 32 candidate mappings and 115 targets without a direct model match. Proposed columns for ten additional inventory-only tables.
- Mapped 16 business documents and seven workflow images. OCR-derived policy details remain provisional.
- Created [database gap analysis](../HRMS-DATABASE-GAP-ANALYSIS.md) and [implementation plan](../HRMS-IMPLEMENTATION-PLAN.md). No application, schema or live record changes.
- Verified field names, document coverage, links and Markdown tables. make check passed with 56 backend tests, 2 AI service tests, import contracts, migration check and frontend typechecks.
- Working tree at handoff contained untracked Phase 0 reports, the source DOCX, docs/sources/ and the pre-existing backend/modules/hrms/migrations/0003_add_employee_profile_photo.py. Preserve local work. Recheck git status before resuming. Keep confidential originals out of commits.
- Next work begins with the Phase 1 permission matrix. Decisions D01–D08 remain open.

## 2026-12-17 · Project memory

- Created docs/memory/README.md for current progress and docs/memory/WORKLOG.md for history. Updated [AGENTS.md](../../AGENTS.md) so future sessions read and maintain both.
- No change to HRMS implementation status. Resume with Phase 1 when requested.
- Verification passed for local links, whitespace, git diff --check and make check (56 backend tests, 2 AI service tests, frontend typechecks and all three import contracts).

## 2026-12-17 · Phase 1 started

- Inspected existing access policies. Added migration 0004, scoped assignment checks and APIs in backend/modules/hrms. UI, protected downloads and verification in progress.

## 2026-12-17 · Phase 1 implemented locally

- Added [access matrix and operator instructions](../HRMS-PHASE-1-ACCESS.md). Preserved base roles and tenant-wide delegation. Added scoped roles for directory and leave/attendance approvals, scheduled starts, expiry, overlap checks and revocation.
- Updated backend/modules/hrms models, access rules, services, selectors, bootstrap, API and tests. Applied additive 0004_scoped_roles to local backend/db.sqlite3 after confirming 0003 was already applied. No production migration.
- Added admin dashboard, recent audit activity, scope management and one-use password recovery in frontend/features/hrms and frontend/apps/web. Updated shared clients for protected media. Disabled debug media serving in backend/config/urls.py.
- Regenerated contracts/openapi/schema.yaml and the TypeScript client. Verified the scope response array and documentation links. make check passed with 63 backend tests, 2 AI service tests, all import contracts and frontend typechecks. Web production build passed. Warnings remain for the test JWT key length and OpenAPI status enum naming.
- Pending production checks include browser walkthrough, private media hosting, strong signing secret and D02 approval. No browser session or production environment was exercised. No email was sent. Branch and project grants require future master and assignment data. Continue with Phase 2 as described in README.md.

## 2026-12-17 · Shared agent setup started

- Inspected root and service instructions, tool settings, Git hooks and CI. Corrected Gemini's Claude-specific content and centralized service pointers. See ADR 0003. Native event adapters and verification are in progress.

## 2026-12-17 · Shared agent workflow

- Centralized service and memory pointers in AGENTS.md. Added native client registrations and moved the four Claude-only checks to scripts/agent_hooks behind scripts/agent_hook.py. See [client matrix and setup](../ai-agents.md).
- Added pre-commit to development requirements, installed it in the backend development environment and installed the Git hook in this checkout. Added adapter checks to scripts/check.sh and CI. Client trust, global permissions and credentials were left untouched.
- Verified the Git hook in an isolated temporary repository. A clean backend sample passed. A deliberately malformed whitespace sample was caught and fixed. Verified post-edit formatting on a disposable file. No live editor sessions were used. Keep the next guardrail design task separate from HRMS Phase 2.

## 2026-12-17 · Owner-approved G1–G8 started

- Replaced conflicting instructions in the root and scoped guides. Owner controls supersede older automation notes and plans. No Git, database, deletion, application changes or G9 actions authorized.

- G2–G7 code added for default-deny decisions, a time-limited owner console, local journal and shared event adapters. Removed automatic Git repository discovery, formatting, stop-time lint and proactive sub-agent instructions. Tests pending.

## 2026-12-17 · G1–G8 repository implementation

- Updated AGENTS.md and service instructions, client configurations, scripts/agent_hook.py, scripts/agent_hooks, scripts/owner_approval.py, scripts/test_agent_hooks.py and docs/guardrails. All prior automation instructions defer to the owner controls.
- Verified 23 offline tests, 50 registered control entries and one synthetic denial through the Codex response adapter and real local journal. No live approvals issued. The journal contains a synthetic blocked event.
- No Git, GitHub, database, deletion, application or OS policy operations. Full make check intentionally excluded because it uses database and application tools. No native editor or production deployment validation.
- Next step belongs to the owner. Review client trust, session IDs, dual registrations and fail-open behavior before enabling tools. Separate G9 authorization is needed for OS-level enforcement. No HRMS Phase 2 approval.

## 2026-12-17 · Phase 1.1 · ASMEP-RBAC-001

- Added ModuleMaster, MenuMaster and MenuPermissionMapping under backend/kernel/accounts. Extended HRMS ScopedRole and kernel AuditLog without renaming existing fields. Added accounts 0004_navigation_masters, audit 0002_auditlog_target_user and hrms 0005_scopedrole_references.
- Updated kernel audit services and HRMS access, access selectors, access and employee services. Added modules/hrms/tests/test_rbac_alignment.py. Documented schema and pending work in HRMS-PHASE-1-ACCESS.md, HRMS-DATABASE-GAP-ANALYSIS.md and memory/README.md.
- Static Python compilation, Ruff lint and format checks passed on 12 files. Inspected migration operations and compared declared fields. No database access, migration application, pytest, make check, Git or deletion. Runtime verification remains pending.
- One-time owner approval for Codex per-command prompts applied only to Phase 1.1. Native hooks remain unverified. No Phase 2 authorization.

## 2026-12-18 · ASMEP-TECH-STACK

- Reviewed dependency files, imports, settings, contracts and container definitions. Added docs/TECH-STACK.md and linked it from getting-started.md and memory/README.md.
- Checked local reference links. The scan did not inspect installed environments, run services, access databases or verify deployment. LLM routing, RAG and object storage integration remain unconfirmed or planned. Phase 1.1 runtime verification remains pending.

## 2026-12-18 · ASMEP-UI-001

- Ported the supplied docs/ui-reference HTML and prompt into frontend/apps/web. Added nine React components, 22 SVG symbols, styles/tokens.css, styles/portal.css, config/modules.config.js, Google Fonts links and JS support in tsconfig. Kept legacy styles on login and existing feature routes.
- Authenticated / now displays the portal instead of redirecting to HRMS. The reference menu changes selection and title only. Existing business pages remain reachable by their original URLs. The HTML defines five desktop popup columns and three mobile columns. The reference-specific design overrides the prior Arial guidance on this dashboard.
- VITE_PREVIEW_AS_ROLE=true enables demo role selection and sample identity. Leave unset for production. With preview off, the existing profile flags select a fallback menu. A server-filtered menu tree is pending. Preview has no effect on server authorization.
- Web TypeScript check and in-memory Vite build passed. Vite reported ignored TanStack use-client directives. CSS and font links checked against the supplied HTML. After matching text nodes, 11 offline Chrome screenshots matched the preview, including desktop, dark mobile, switcher, Engineering, month navigation and all five roles. Used a simulated profile, blocked network and isolated browser profiles under web/node_modules. Online font rendering and real login flows remain unverified.
- Native sandbox startup failed. Individual commands used Codex approval. No installs, database actions, Git operations or cleanup. Browser profiles were retained under the existing no-deletion rule.

## 2026-12-18 ? ASMEP-STYLE-001

- Recorded the owner's response style in AGENTS.md, docs/ai-agents.md and docs/memory/README.md for agents and sub-agents.
- The owner will review the new AGENTS.md hash and refresh the integrity baseline manually.

## 2026-12-18 · ASMEP-RBAC-004

- Reused hrms_accessrole under kernel/accounts. Added user_role, role_permission, user_role_session, module icon and menu code. New migrations are accounts 0005_shared_access and hrms 0006_shared_role_state. Historical migrations preserved.
- Added JWT role session validation, default assignment and Employee fallback, per-login switching, token version checks, logout, navigation, audited Global APIs, project filtering and HRMS active role checks. Added seed_navigation with separate activation and dry run.
- Integrated the switcher in both web headers and server navigation on the dashboard. Updated the auth and API packages, OpenAPI contract and docs/GLOBAL-RBAC.md.
- Web TypeScript and in-memory Vite build passed. Ruff, isolated Django checks with dummy backend, migration state comparison, in-memory rule checks and contract regeneration passed. The generator reported a status enum naming warning. Vite ignored dependency use-client directives.
- Added modules/hrms/tests/test_role_sessions.py. No database or Git access, migration application, seed execution, pytest or real login verification. Owner rollout and testing remain pending. Review non-employee accounts, custom HR rights and assignments before enabling any tenant. Branch scope and a dedicated Global admin editor remain future work.

## 2026-12-19 · ASMEP-PROFILE-005

- Updated the dashboard and feature headers with one profile dropdown, current role, project labels, photo fallback, role selection, profile links and sign out. Removed the standalone native role select.
- Added batch label lookup through the PMG interface and scope configuration. Updated the my-roles serializer, regression assertions and OpenAPI schema. No migration required.
- TypeScript, in-memory Vite build, Ruff and database-free Django checks passed. Offline Chrome with simulated data verified desktop and mobile layout, role selection, pending status, outside click and Escape. Real login, database tests and live token replacement remain unverified. No database, Git, install or cleanup operations.

## 2026-12-19 · ASMEP-LAYOUT-006

- Moved authenticated feature routes under frontend/apps/web/src/components/AppLayout.tsx. Removed the duplicate feature header and HRMS sidebar from rendering. Login keeps its existing styles.
- Updated App, Header, RoleSwitcher, HRMS routes and account pages. Added config/routes.ts and styles/features.css. Account links carry the current module and expanded group in router state. Existing feature guards remain in place.
- Web TypeScript and in-memory Vite build passed. Offline Chrome with a sample Site Engineer verified a persistent PMG header and sidebar through profile, password, dashboard and project navigation at 1300px light and 390px dark. No horizontal overflow on the profile page. No live account writes or database checks. Menus without an implemented destination retain dashboard selection behavior.

## 2026-12-19 · ASMEP-COMPACT-007

- Combined the photo and employee summary, reduced spacing and grouped employment details and five contact inputs. Added personal email to the existing profile update request and displayed employment type. Kept the full joining date and positioned Save changes beside the title.
- Updated MyProfile.tsx, scoped features.css and the optional employment_type in the frontend auth type. No backend change.
- TypeScript and the in-memory web build passed. Offline Chrome used sample data at 1300, 950 and 390 pixels to check layout, five controls, the joining year and account navigation. Live saving and photo upload were not exercised.

## 2026-12-19 · ASMEP-PROFILE-008

- Updated MyProfile.tsx and profile-only styles in features.css. Added Back with dashboard fallback, reduced photo spacing and restored employment rows next to the contact form. Save Changes is inside Contact details.
- TypeScript, web build and offline Chrome checks at 1300px and 390px passed using sample data. Back navigation and form placement verified. Live uploads and saving were not tested.


## 2026-12-19 · Phase 1.3 · ASMEP-GLOBAL-013

- Added Global management pages under frontend/apps/web/src/app with shared navigation, styles, masters, assignment editing, permission matrix, session controls and audit history. Role Hierarchy summarizes assignments by scope without adding role inheritance.
- Extended backend/kernel/accounts and kernel/rbac with scoped admin lists, audited session revocation, navigation codes and scope labels. Added service and API coverage in backend/modules/hrms/tests/test_role_sessions.py. Updated contracts/openapi/schema.yaml and docs/GLOBAL-MANAGEMENT.md.
- Passed targeted Ruff, DB-free Django checks, migration comparison, schema generation, web TypeScript, in-memory Vite build and offline Chrome fixture flows at desktop and mobile sizes. Schema status enum naming and bundler directive warnings remain.
- No database access, Git, dependency changes or deployment. Pending approval for database-backed tests, make check and live tenant verification.


## 2026-12-19 · ASMEP-GLOBAL-0131

- Added tenant-scoped account creation and updates, employee choices, session invalidation, account audit records and per-user filters under backend/kernel/accounts and backend/config. Refreshed contracts/openapi/schema.yaml and extended backend/modules/hrms/tests/test_role_sessions.py.
- Added frontend/apps/web/src/components/ActionMenu.tsx and app/Users.tsx. Updated the Global workspace, editor, data requests and styles. Use the row menu for details, editing, password reset, role mapping, activation, sessions and audit history. Existing employee links cannot be reassigned from this screen.
- Targeted Ruff, DB-free Django checks, migration comparison, web TypeScript and Vite passed. Offline Chrome fixtures exercised the action menu, selected-user routes, keyboard dismissal, outside click, password and status requests and mobile account creation. Schema enum naming and bundler directive warnings remain.
- Pending database tests, full make check and live acceptance with authorized test accounts. No Git operation, database access, deployment or dependency installation.


## 2026-12-19 · ASMEP-USERS-0132

Updated frontend/apps/web/src/app/Users.tsx and styles/global.css. Session counts respect search, role and account status before applying the session filter. The list refreshes every 30 seconds while visible. Web TypeScript, in-memory build and offline Chrome checks passed for both filters, combined account status and mobile width. Live verification remains pending.


## 2026-12-19 · ASMEP-RBAC-014

- Added four regression cases in backend/modules/hrms/tests/test_role_sessions.py for three-role switching, five permission actions and audit records, session expiry and reactivation, and standalone account provisioning and revocation.
- Fixed backend/modules/hrms/tests/test_leave.py to read the leave year when verifying manager approval, rejection and release of balances across a calendar boundary. Production behavior was unchanged.
- Ran pytest against modules and kernel with SQLite in memory, synthetic accounts, disabled network and no environment file. Final result was 84 passed. The first targeted run warned about the test signing key length. Subsequent runs used an ephemeral test key without changing deployment settings.
- Passed targeted Ruff, Django model and migration checks, web TypeScript, in-memory Vite build and eight offline Chrome fixtures covering direct Global routes, missing Users permission and view-only controls. No live database, real login, deployment or Git operation. Full make check and production database validation were outside this isolated run.


## 2026-12-19 · ASMEP-ORG-020

- Compared nine masters with the Word design and existing source. Extended the existing HRMS Company, serializer, master service and tests. Generated 0007_company_master offline with eight fields and tenant code uniqueness. No columns renamed or data copied.
- Added parent menu codes in kernel navigation and refreshed contracts/openapi/schema.yaml. Added the web Company Master page, routing and HR sidebar entry using Core Master Setup rights. See docs/PHASE-2-ORGANIZATION.md.
- Passed targeted Ruff, isolated Django checks, zero migration drift, offline serializer cases, web TypeScript, Vite and mock Chrome checks including mobile create, view, edit, status toggling and restricted access. Existing schema enum and bundler directive warnings remain.
- No database access, migration execution, pytest, full make check, Git or deployment. Database tests and live role verification remain pending. Next proposed scope is Branch and Location.


## 2026-12-19 · ASMEP-ORG-021

Batch A. Added shared MasterControls and compact master styling. Pending schema, services, screen integration and verification.


## 2026-12-19 · ASMEP-ORG-021

Batches B to E schema. Added eight HRMS masters, branch membership, master actor references, branch grant type, location and PMG project fields in source. Migration verification pending.


## 2026-12-19 · ASMEP-ORG-021

Batches B, C and E. Added master API registrations, company and hierarchy checks, file and geo validation, actor tracking, record history and idempotent employment defaults. Seed command not run against live data.


## 2026-12-19 · ASMEP-ORG-021

Batch D. Reused PMG Project with organization fields and HR master API, kept the original PMG route and resolved cross-module IDs through public interfaces. Added geofence configuration on Location.


## 2026-12-19 · ASMEP-ORG-021

Batch F. Added per-master policy keys, separate deactivation rights, branch scope validation and selection. Existing menu codes retained. New labels require the tenant navigation seed before rollout.


## 2026-12-19 · ASMEP-ORG-021

Batch A to F integration. Wired shared list, form, search, summary, sort, pagination, action menu, history, access checks and branch selection. Initial five master-specific test scenarios passed in memory. UI checks pending.


## 2026-12-19 · ASMEP-ORG-021

Batch G. Completed 13 master endpoints and screens, actor tracking, branch grants, PMG interfaces, audit history, navigation and default seed commands. Added the tracker and rollout guide, updated implementation plan, schema and generated client. The original gap analysis is unchanged.

Final isolated run passed 95 tests across kernel and modules using SQLite in memory, network disabled, synthetic users and a temporary signing key. Targeted Ruff, Django checks, zero migration drift, OpenAPI generation, four TypeScript checks and in-memory web build passed. Chrome fixtures exercised all 13 listing, view and add screens plus audit, deactivation, discard prompt, mobile branch creation and direct access restrictions. The initial read-only check expected one option. The corrected check confirms View Details and Audit History with no write option. Schema status enum naming and Vite directive warnings remain.

No Git, live DB, installs, deployment or full make check. HRMS 0009 finalizes the new document type table name and protects department parents. Staging, actual tenant menu refresh, role review, HR value approval and legacy reconciliation remain with the owner.


## 2026-12-19 · ASMEP-NAV-022

Moved Shifts and Geo-fencing to Attendance & Shift Management and KRA and KPI to Performance Management in backend and web configs. The owner-run navigation seed moves existing Core Master Setup rows by code, preserves IDs and direct rules, audits moves and reports inherited access changes. Ruff, 28 isolated tests, TypeScript and Vite passed. No live changes. Preview seed_navigation with --dry-run before applying for each tenant.

## 2026-12-19 | ASMEP-SEED-023

Extended backend/modules/hrms/management/commands/seed_hr_masters.py with
services/master_catalogue.py and tests/test_master_catalogue.py in HRMS.
Added 21 departments, 70 designations, 12 editable grades, 33 qualifications and 36 document types.
Department and grade rows use company scope. Designation names remain tenant-unique.
Document types and qualifications are tenant-wide. No blanket mandatory upload rule.
Conflicts preserve existing rows. An inactive or mismatched ENG blocks its eight children.
Existing grade edits survive reruns when the code remains stable. Creation uses the audited service.
Ruff passed. All 12 targeted catalogue and organization tests passed on isolated in-memory SQLite,
including an admin grade PATCH. Test-only default JWT key length warnings occurred.
No live DB, full make check or HR-specific login test. Owner preview, conflict review and apply pending.

## 2026-12-19 | ASMEP-SEED-024

Updated backend/modules/hrms/services/master_catalogue.py, management/commands/seed_hr_masters.py
and tests/test_master_catalogue.py under HRMS. Added relationships, skills and an explicit Mumbai
Office seed based on the offer letter example. HR confirmation and live rollout remain pending.
Ruff and format checks passed. All 14 targeted tests passed on isolated in-memory SQLite,
including repeat runs, scope, dry runs and preservation of manual changes. Eight test JWT key
length warnings occurred. No live database, migrations or full make check.

## 2026-12-21 | ASMEP-EMP-032

Added Group 1 models and exports, services/employee_service.py and profile_service.py,
api/v1/serializers/employee.py field exclusions, migration 0010 and tests/test_employee_profile.py
under backend/modules/hrms. Declared cryptography in backend/requirements/base.txt without
installing it. Updated the tracker and HRMS-PHASE-3-EMPLOYEE.md. Isolated HRMS tests passed
102 with one encrypted round-trip skipped. Missing key handling and share limits passed.
Ruff, format, Django system and migration checks passed. No live database, Git, install,
full make check or deployment. Pending owner dependency and secret setup, legacy mapping review,
staging migration and remaining batches 3F through 3N.

## 2026-12-21 | ASMEP-EMP-032 follow-up

Owner reported successful application of HRMS 0010. Confirmed cryptography 51.0.1 in the backend
environment. All 103 isolated HRMS tests passed, including nominee encryption with an ephemeral key.
No live database or deployment key was inspected. Next planned batch is 3F.

## 2026-12-21 | ASMEP-EMP-033

Added HRMS models/records.py, services/employee_records.py, migrations 0011 and 0012,
tests/test_employee_records.py and updated model exports, employee models and serializers,
employee and profile services, test key fixture, tracker and employee rollout guide.
110 isolated HRMS tests passed. Ruff and Django checks passed with no HRMS migration drift.
Synthetic SQLite 0010 to 0012 preserved bank and employee IDs, leading zeros and document
verification. No live deployment, external key access, full make check or PostgreSQL rehearsal.
Owner must provision HRMS_PRIVATE_KEY and plan backup and downtime for the table rename.
Next is Group 3. Sensitive question collection remains policy-gated.

## 2026-12-21 | ASMEP-EMP-034

Owner reported successful Group 2 migrations. Added HRMS 0013, workspace serializers and views,
onboarding and service checks, directory selectors, login controls in config/role_scopes.py,
kernel RBAC mapping, language seed, HRMS tests and contracts/openapi/schema.yaml. Updated web
AppLayout and HRMS feature pages, schema and navigation. See the employee rollout guide.
116 HRMS tests passed on synthetic SQLite. Ruff, migration checks, TypeScript and isolated
Vite builds passed. Chrome used mock data only in separate dist/employee-check-034 and 034b
build folders. OpenAPI has two status naming warnings, zero errors. No live migration, Git,
installs or full make check. Staging sign-off, 0013 and Group 4 remain pending.

## 2026-12-21 | ASMEP-EMP-035 | Employee Master layout

- Compact directory filters, shared Add and Edit profile progress with Returned corrections, centered form controls.
- HRMS and web typechecks and isolated Vite builds passed. Offline Chrome with synthetic markup and app styles measured 1 row at 1280px, 2 at 950px and 720px, 3 at 360px. Both action groups centered.
- Live app review pending. No backend or database changes. Group 4 Excel import remains pending.

## 2026-12-21 | ASMEP-EMP-036 | Add employee panel

- Placed compact progress above the shared Add employee panel. Removed the separate page title and subtitle. Kept centered form actions.
- HRMS and web typechecks and isolated Vite build passed. Offline Chrome using synthetic markup measured 36px desktop and 50px mobile progress, 8px gap and no horizontal overflow at five widths. Live UI review pending.

## 2026-12-21 | ASMEP-EMP-038 | Employee forms and HRMS storage

- Employee projects now use the same tenant, company, active flag and branch filter as assignment validation. Branchless company projects remain eligible. Language options use active language names. Run the existing languages seed for tenants without rows.
- Shared date controls use DD-MM-YYYY and ISO submission. Labels and dropdowns capitalize visually. Access and Offboard controls align.
- HRMS_ENCRYPT_SENSITIVE_DATA defaults to true. Local/test false stores new private values with a readable plain:v1: prefix. Production always encrypts new values. Existing data is not converted. Retain both keys. Authentication and permission checks are unchanged.
- 118 isolated HRMS tests passed. Django checks, Ruff, frontend typechecks, isolated Vite build and synthetic Chrome date and alignment checks passed. Live seed, project mapping and UAT remain owner tasks. No migration required.

## 2026-12-21 | ASMEP-UI-039 | Employee Master actions

- EmployeeDirectory now uses a native auto popover for the existing role-filtered actions. It opens above or below the trigger, closes on outside interaction, scroll, Escape or selection, and supports arrow keys.
- HRMS and web typechecks and isolated Vite build passed. Offline Chrome with synthetic rows confirmed zero row height change, both opening directions, Escape focus return and Edit profile selection. Live UAT pending.

## 2026-12-24 | ASMEP-EMP-044K-3 | Employee import handoff

- Added docs/HRMS-EMPLOYEE-IMPORT.md. Updated docs/HRMS-PHASE-3-EMPLOYEE.md,
  docs/HRMS-IMPLEMENTATION-TRACKER.md, docs/memory/README.md and this log.
- Recorded owner UI results for validation, creation, duplicates, unchanged and
  modified updates, upsert, invalid rows and cancellation. Preview counts can
  include unchanged employees that execution skips.
- The focused owner run passed 60 tests with 44 JWT warnings. Inventory found
  135 top-level test functions in 20 files. No test suite or database action
  was run during this documentation phase.
- Next is owner-run isolated import regression. Post-change visual review is
  deferred. Check remaining field mappings and rollout prerequisites in the guide.

## 2026-12-24 | ASMEP-EMP-044K-5 | Import regression closure

- Recorded the owner's ASMEP-EMP-044K-4 result in docs/HRMS-EMPLOYEE-IMPORT.md,
  docs/HRMS-IMPLEMENTATION-TRACKER.md and docs/memory/README.md.
- Employee import suite passed with 257 tests and 54 warnings in 36.61 seconds.
  PyJWT reported a 9-byte HMAC key during API tests. Test configuration review
  remains open. No tests or database operations were run during this update.
- Visual review remains deferred. Field checks, frontend exit status and target
  deployment checks remain open. Next proposed task is ASMEP-EMP-045 for
  Phase 3 gaps and legacy reconciliation.

## 2026-12-24 | ASMEP-REC-001D | Recruitment planning

- Added docs/HRMS-PHASE-4-RECRUITMENT.md and docs/HRMS-RECRUITMENT-TRACKER.md.
  Updated docs/HRMS-IMPLEMENTATION-TRACKER.md, docs/memory/README.md and this log.
- Recorded owner decisions on manual vacancies, restricted visibility, hiring capacity,
  draft employee conversion and HR-reviewed resume entry without OCR. Existing applicant
  and vacancy APIs need compatibility checks. No new application behavior was implemented.
- Source and document review informed the design. No runtime, database, external AI or
  deployment checks were performed. Offer order, CTC rules and checklist conflicts remain open.
- Next proposed work is REC-002 master integration inspection. EMP-045A remains deferred.

## 2026-12-24 | ASMEP-REC-002 | Recruitment masters

- Added RecruitmentSource and InterviewType in backend/modules/hrms/models/core.py and
  models/__init__.py, migration 0015_recruitment_masters.py, services/master_data.py
  validation, services/master_catalogue.py entries and management/commands/seed_hr_masters.py
  opt-in seeds. Existing default seeds and workflow statuses remain unchanged.
- Updated HRMS api/v1/views/core.py, api/v1/serializers/core.py and api/v1/urls.py.
  Added tests/test_recruitment_masters.py and frontend/apps/web/src/config/masters.ts entries.
  Shared web fields use the master definitions. The HRMS settings schema was unchanged.
- Updated docs/HRMS-PHASE-4-RECRUITMENT.md, docs/HRMS-RECRUITMENT-TRACKER.md,
  docs/HRMS-IMPLEMENTATION-TRACKER.md and docs/memory/README.md.
- HRMS Ruff lint and formatting passed across 124 Python files. Menu and policy integration
  needs verification. Owner migration, seed, regression, OpenAPI regeneration, client and
  browser checks remain pending. No database or source control operations were performed.

## 2026-12-24 | ASMEP-REC-003A-K | Manual vacancy management

- Extended HRMS recruitment models, migration 0016, services, selectors, serializers, jobs API
  and service/API tests. Added tenant numbering, active master checks, skills, history,
  internal visibility, vacancy locks, last-slot closure and draft conversion.
- Updated kernel role policy, navigation manifest, web routes and static menu. Added HRMS
  vacancy pages, form schema, styles, queries and vacancy-specific candidate navigation.
- Updated recruitment guide, trackers and memory. REC-002 owner results apply to migration 0015.
- Ruff lint and format checks passed. No database or source control actions by the agent.
  Owner checks remain for migration, menu seed, grants, tests including PostgreSQL concurrency,
  OpenAPI generation, client, typechecks and browser behavior. Review legacy company assignments.

## 2026-12-24 | ASMEP-REC-004A-J | Candidate management and resume review

- Owner reported REC-003 UI review, both typechecks and 40 passing tests. The PostgreSQL
  concurrency test was skipped. Navigation dry-run reported no writes.
- Extended HRMS models and migration 0017, candidate services, selectors, API and Candidates
  permission mapping. Preserved legacy applicants without automatic linking.
- Added the Candidates directory, reviewed form, local PDF and DOCX suggestions, master
  matching, duplicate checks, application links, private database resume versions and tests.
- Updated the Phase 4 guide, both trackers and memory. Ruff checks passed. No Git, database,
  dependency installation or runtime tests by the agent. Owner verification includes Poppler,
  schema and client generation, migration, tests, typechecks and browser checks. Review storage,
  retention and legacy reconciliation before rollout.

## 2026-12-26 | ASMEP-REC-005A-K | Application tracking and interviews

- Owner reported REC-004 checks, 54 passing tests, one PostgreSQL skip and both typechecks.
- Added application history, stages, interview scheduling, panel membership, feedback, manual
  invitation tracking, migration 0018, API endpoints, role mapping and four navigation entries.
  Updated the legacy offer transition regression test with explicit owner approval.
- Added HR and panel screens, API hooks, validation and tests. Updated Phase 4 and trackers.
- Ruff lint and format checks passed. Owner verification pending for runtime, migration,
  navigation, permissions, PostgreSQL conflicts, OpenAPI, client, typechecks and browser.
  No email sending, database or source control operations by the agent.

## 2026-12-26 | ASMEP-REC-006B-6 to 006B-10 | CTC configuration and proposals

- Added HRMS proposal model and migration 0020, configuration services and selectors, allowance
  and professional tax band support, REST endpoints, HRMS access checks and service/API tests.
- Registered CTC Configuration in kernel navigation and mapped configuration and calculation
  actions in kernel RBAC. Existing CTC Calculation uses selected applications.
- Added HRMS forms, Zod schemas, queries, proposal history and finalization, web routes and
  static menu entry. Configuration changes require new versions. Only tenant-wide authorized
  assignments can access the new workflows. Location-based PT requires configured bands.
- HRMS Ruff check and format check passed. No migrations, database operations, runtime tests,
  typechecks, browser checks, schema generation, client generation or Git actions by the agent.
- Owner checks include migrations 0019 and 0020, navigation seed and grants, proposal and role
  regressions, API schema, client generation and UI verification. Review policy rates and manual
  TDS before use. Finalization does not change application stage, issue an offer or run payroll.

## 2026-12-26 | ASMEP-REC-006C-4 to 006C-11 | Offer management

- Added tenant offer records, migration 0021, controlled salary revision, issue and verified
  hiring gates, authenticated downloads, optional email, UI, tests and handoff notes.
- Reused the Offers menu. Adapted a separate text-branded template without the source
  signature or legal footer. The original remains unchanged.
- Ruff checks and both frontend typechecks passed. SQL-blocked Django import and in-memory
  DOCX sample checks passed. No database, Git or mail actions performed.
- Owner verification remains for migrations, pytest, grants, schema and client generation,
  browser workflow, PDF layout, storage readiness and legacy application reconciliation.

## 2026-12-26 | Cross-machine progress reconciliation

- Owner reported employee import tests with 257 passes and exercised validation, create,
  update, upsert, invalid and cancelled batches. Recruitment masters had 26 passes and
  migration 0015. Vacancy tests had 40 passes, candidate tests 54 and interview tests 57.
  These are overlapping runs. PostgreSQL lock cases were skipped where unavailable.
- The CTC run had 73 passes and one skip. Owner applied 0019 and 0020, seeded navigation,
  exercised all three modes and confirmed finalization. Prior test output included JWT
  key length warnings. Review deployment secrets without recording them in memory.
- Owner screenshots show a draft, superseded revision, accepted revised offer, uploaded
  signed PDF and completed verification. Full offer suite and PDF rendering review remain open.
- REC-007A-1 reviewed joining checklist, ESI Form 1 and EPF Form 2. Owner confirmed
  final checks after document submission. Next REC-007A-2 includes Form 11 review.
  Defer private offer storage migration and preserve existing signed records.

## 2026-12-26 | ASMEP-OPS-001C through K

- Updated README.md, docs/memory, HRMS trackers, Phase 4 guidance, Linux installation,
  deployment, backup/restore and development handoff documentation.
- Updated backend requirements, recorded the observed Linux environment separately,
  documented the AI manifest and added image prerequisites, Docker exclusions, standalone
  deployment, frontend Nginx, Make targets and scripts for native setup and source packaging.
- Seven Bash syntax checks, both YAML parses and backend pip check passed. In-memory
  synthetic tar test retained six expected paths and excluded thirteen private or generated
  examples. These checks do not validate a real archive, Compose runtime or restore.
- No database operation, package installation, actual backup, deployment, source control
  operation or live secret inspection. Owner must validate target versions and recovery.

## OPS-002 | Native SQLite backup handoff

- Owner confirmed backend/db.sqlite3. Added make backup, make verify-backup, scripts/backup-full.py,
  backup-full.sh, verify-backup.sh and setup checks. Updated README, recovery instructions,
  source exclusions and cross-machine handoff.
- Includes a SQLite snapshot, local media, private documents and project .env files in
  one encrypted archive. External keys and object storage remain separate.
- Bash syntax checks for the two new wrappers and synthetic in-memory tar checks passed.
  No live database, environment secrets, archive creation, GPG round trip, Git action
  or restore was performed by the agent. Owner backup and restore drill pending.

## 2026-12-26 | ASMEP-OPS-003 | Standalone SQLite restore

- Owner reported a verified encrypted backup with 582 files including 2 media files.
  No passphrase, secrets or employee data recorded.
- Added scripts/restore-full.sh, Makefile restore target, README and Linux setup,
  recovery and development handoff instructions. Supports format 1, new directories,
  extract-only and retrying setup with verified original files.
- Bash syntax and both embedded Python syntax checks passed. An in-memory format 1
  archive passed validation. Eleven synthetic rejection cases passed.
- No actual encrypted archive or database access, package installation, live restore,
  deletion or source control operation by the agent. GnuPG, SQLite, dependency setup
  and Django runtime checks remain for the owner on a fresh target.
- The next HRMS task remains ASMEP-REC-007A-2.

## 2026-12-31 | ASMEP-REC-007A-2 through 007C-K | Pre-onboarding

- Reviewed Form 11 and the existing conversion and profile gates. Owner approved
  draft conversion after signed acceptance and final checks after document submission.
- Added migration 0022, tenant code allocation, candidate section transfer, offer and
  CTC links, reservations, release history, scoped APIs, navigation and dashboard.
  The compatibility hire route now creates a draft reservation. Code claims survive
  release. Existing signed documents and verification history are retained.
- Added service, API, permission and code tests. Updated direct hire and offer tests.
  Ruff and format checks passed on 27 Python files. HRMS and web typechecks passed.
  SQL-blocked Django import verified routes and migration import only.
- No database operations, test suite, Git, schema regeneration, invitation or deployment
  by the agent. Owner checks in the phase guide remain pending. Verify SQLite contention,
  code sequence, permissions, payroll exclusions and UI before rollout.
- Next is REC-008 restricted invitations. Preserve the future private storage task.
  REC-011 includes Form 11, EPF Form 2 and ESI Form 1. REC-012 owns final verification.

## 2026-12-31 | ASMEP-REC-008 | Restricted onboarding portal

- Owner showed the REC-007 draft and vacancy reservation. Added migration 0023,
  separate portal credentials, invitation history and temporary sessions. No regular
  employee user or role is provisioned. Revocation and release invalidate access.
- Added seven-day links, password setup and change, 30-minute sessions, scoped PDF
  download, local preview, optional SMTP and a separate web entry at /onboarding.
  Shared apiFetch skips workforce authentication only when requested by the portal.
- Ruff and formatting passed for 19 Python files. Both frontend typechecks passed.
  With SQL blocked, Django imported the migration, registered eight routes and
  rendered a synthetic invitation. No database tests, migration execution, schema
  generation, browser checks, external delivery or source control operation by agent.
- Owner checks in the phase guide remain pending. Next is REC-009 under My Onboarding.
  The forms and appointment letter remain disabled pending their respective tasks.

## 2026-12-31 | ASMEP-REC-009A-1 and REC-009A-2 | Employee information review

- Owner screenshot shows the REC-008 restricted dashboard. Other portal checks remain open.
- Compared all four PDF pages with existing employee records. Conversion transfers
  partial data. Confirm structured addresses and language abilities. Resolve Aadhaar
  storage and special training mapping before implementation. Keep login email protected.
- Updated the 16 disabled My Onboarding entries, including Professional Training,
  Additional Information and Professional References. The owner requested one EPF Form
  for Form 11 and Form 2 and a separate ESIC Form. Form entry remains pending.
- Next is REC-009B for business rules and technical design. REC-010 covers documents,
  REC-011 statutory forms and REC-012 final verification after document submission.
  No database or backend changes in this review.

## 2026-12-31 | ASMEP-REC-009B through K | Employee information

- Approved defaults and implemented 12 restricted sections using the existing portal
  session and employee records. Added migration 0024, encrypted partial drafts,
  section revisions, completion tracking and submission and correction models.
- Mandatory identity fields follow recognized active mandatory document codes.
  Confirm local mappings, collection policy and HRMS_PRIVATE_KEY before live use.
- Ruff format and checks covered 12 Python files. HRMS and web typechecks passed.
  Added service, API and access tests. No database access, pytest, migrations,
  contract generation, live browser verification or source control operations by agent.
- Follow [owner checks](../HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-009).
  Next is REC-010 documents, REC-011 EPF Form and ESIC Form, then REC-012 submission,
  correction and HR verification. Private storage migration remains deferred.

## 2026-12-31 | ASMEP-REC-010 through REC-014

- Added restricted joining uploads, encrypted version history, EPF and ESIC data,
  declaration snapshots, HR corrections, verification and joining confirmation.
- Added appointment templates, draft PDF review, signed return, regular login setup,
  vacancy conversion, access revocation and deferred employee creation event.
- Added migrations 0025 through 0028, menu registration and service/API tests.
- Ruff, both typechecks and SQL-blocked imports and synthetic Word rendering passed.
  No database operations, pytest, live PDF conversion, schema generation, browser
  checks, external delivery or source control operations by agent.
- Resume with [owner checks](../HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-010-through-rec-014).
  Validate review templates before official use. Separate private file storage is deferred.

## 2026-12-31 | ASMEP-REC-015-FULL | Recruitment and onboarding static review

Reviewed the Phase 4 plan, tracker, prior handoffs, kernel and HRMS sources,
web integration, tests and generated contracts. Implementation reaches REC-014.
The following describes the intended flow traced in source. Live acceptance is open.

1. Configure recruitment masters, create a vacancy, register the candidate,
   review resume suggestions and map the application to an opening.
2. Schedule interviews, record feedback or a reasoned waiver, select the candidate,
   review and finalize CTC, then draft, revise and issue the offer.
3. Record acceptance and signed evidence. Reserve an opening and employee code,
   create the pending profile and issue restricted onboarding access.
4. Complete 12 profile sections with encrypted drafts and revision checks.
   Upload joining evidence, complete applicable EPF and ESIC forms, accept the
   declaration and submit. HR can return selected sections for resubmission.
5. Review evidence, physical photographs, declaration, background and references.
   Confirm actual joining, generate and preview the appointment, issue it and
   collect the signed return.
6. Activate the employee, convert the reservation to a hire, revoke portal access,
   provide one-time account setup and publish the deferred employee creation event.
   Verify regular login and downstream leave allocation during acceptance.

### Findings and remaining checks

- backend/modules/hrms/api/v1/urls.py registers CTC, offers, onboarding cases,
  portal and joining routes missing from contracts/openapi/schema.yaml and
  frontend/packages/api-client/src/generated/schema.d.ts. Under separate approval,
  generate and validate the schema, regenerate the client and repeat typechecks.
- Migration dependencies link 0023 through 0028. The owner must verify backup,
  key continuity, applied migrations, navigation, role grants and isolated tests.
  No database state was inspected.
- test_onboarding_end_to_end.py sets section progress directly and mocks document
  conversion. Check all sections in the browser with synthetic data, real Word/PDF
  output, HR-approved statutory templates and signed appointment handling.
- Check tenant and role isolation, invitation expiry, stale revisions, upload
  rejection, corrections, no-show release, duplicate activation, rollback,
  concurrency, hire counts, session revocation and password setup.
  See [owner checks](../HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-010-through-rec-014).
- Static inspection only. No tests, browser sessions, migrations, schema generation,
  external delivery or application edits. Private storage migration remains deferred.

### Owner direction

Next is ATT-001, an attendance gap review with no mandatory shift assignment.
Preserve existing shift support and defer shift management as an optional add-on.
Proceed to Leave Management after Attendance Management. No policy defaults approved.

## 2026-12-31 | ASMEP-ATT-FULL-IMPLEMENT | Attendance Management

- Updated kernel RBAC and HRMS services, selectors, APIs and screens. Added dated
  company and location policies, pair-based work and breaks, personal calendar,
  manual corrections, overtime decisions, Excel import and export, monthly register,
  locking and controlled reopening. Reused existing correction approvals and menus.
- Added migration 0029 and six test files. Extended leave guards and restoration
  from punch history. Left payroll formulas unchanged. Shift management stays deferred.
- Ruff check and format check passed for the configured kernel and HRMS scope.
  Migrations are excluded by Ruff configuration. HRMS and web TypeScript checks passed.
- No database access, migration execution, pytest, schema generation, live device
  calls, browser verification or source control operations. No policy was activated.
- Review [Phase 5](../HRMS-PHASE-5-ATTENDANCE.md) before rollout. Older terminals
  need the tenant header. Validate existing multi-punch data, location and timezone
  handling, permissions, imports and leave reconciliation. Keep production closing
  deferred until Phase 6 reconciliation. Leave Management is the next module.

## 2026-12-31 | ASMEP-API-001 | Schema metadata and owner verification

- Owner reported successful migration 0029, a clean Django system check and no
  HRMS model drift. Attendance passed 15 tests and the combined leave, payroll
  and recruitment run passed 18. These overlap with the full HRMS run.
- Full HRMS result before schema edits was 523 passed, four skipped and 110 JWT
  key length warnings under test settings. Two row lock tests require PostgreSQL
  and two resume parser tests require Poppler. Production key settings were not inspected.
- Owner schema baseline was zero errors and 22 warnings, 15 unique. Added distinct
  HRMS schema names for interview history, offer decisions, pre-onboarding decisions
  and history, and portal login. Annotated offer events and verification, the import
  batch UUID, list and detail operation IDs, and enum names in base settings.
- Ruff lint and format checks passed across HRMS, kernel and config, 280 files formatted.
  No database access, runtime tests, schema generation or client edits by the agent.
  Owner to rerun strict schema validation, review any remaining enum collisions,
  regenerate contracts and client, typecheck both projects and verify UI and devices.

## 2026-12-31 | ASMEP-API-002 | Project and application status names

- Owner reported a clean Django system check. Strict schema validation after API-001
  returned exit 1 with two warnings and zero errors, down from 22 warnings.
- Added ProjectStatusEnum for Status851Enum and ApplicationStatusEnum for Status749Enum
  in backend/config/settings/base.py using the owner-provided choice values and labels.
- Ruff lint and format checks passed for backend/config (11 files). Owner to rerun
  strict validation before regenerating the contract and client. No runtime validation,
  database operations or generated file changes by the agent.

## 2026-12-31 | ASMEP-ATT-UI-001 | Attendance sidebar

- Owner reported strict validation exit 0 after API-002 and successful client generation.
  No make schema output was provided. The owner screenshot showed Mobile Punch under
  the existing parent on an administrator account without an employee profile.
- Added 16 distinct attendance destinations alongside Shifts and Geo-fencing.
  Updated navigation, scoped visibility, HRMS routes, personal and team screens,
  summary cards and report filters. Reused the current attendance APIs.
- Added the owner-only rollout procedure for seed_navigation with --attendance-only.
  Preview before applying. Review custom placements, menu grants and active highlighting.
- Ruff lint and formatting passed for kernel and HRMS. HRMS and web typechecks passed.
  Static mapping matched all 16 destinations. No database operations, seeding, runtime
  tests or browser verification by the agent. Attendance calculations are unchanged.

## 2026-12-31 | ASMEP-LVE-FULL-IMPLEMENT | Leave Management

- The owner deferred Attendance UI corrections. Shift management remains optional.
- Added HRMS migration 0030 with 13 models and backward-compatible request fields.
  Updated policies, allocations, day parts, approvals, ledger posting, adjustments,
  protected evidence, comp-off, encashment, attendance impacts and period closing.
  Added reports, Excel credits, 21 menu destinations and a leave-only seed option.
- Added 12 test files with 16 new cases. Ruff lint and format checks passed for
  kernel and HRMS. Both TypeScript checks passed. Static route mapping covered 21 items.
  The migration was compared against the proposed model fields. Ruff excludes migrations.
- No database access, pytest, migration execution, browser or LibreOffice checks,
  contract generation, seeding, external services or source control operations.
- Follow [owner rollout](../HRMS-PHASE-6-LEAVE.md#owner-rollout). Confirm D06,
  carry, current credits, evidence controls, delegated access, locking and payroll.
  Accrual and expiry require HR processing. Encashment emits a finance event only.
  Payroll is the next planned module after acceptance.

## 2026-12-31 | ASMEP-LVE-002-FIX

- Owner reported 26 passes and one failure during monthly policy activation.
- Updated `backend/modules/hrms/services/leave_policy.py` to validate employment
  from the assignment after extracting it from the policy data.
- Extended `backend/modules/hrms/tests/test_leave_management_api.py` to check
  monthly allocation replay for company-wide and employment-specific policies.
- HRMS Ruff lint and format checks passed. Owner rerun of the isolated leave
  suite is pending. No database operations or migration changes.

## 2026-12-31 | ASMEP-LVE-003-MENU

- Owner confirmed migration 0030, 28 leave tests passed, HRMS 540 passed, four skipped
  and 110 JWT warnings. Django, migration consistency and strict schema checks passed.
  Client generation succeeded. Confirm the source schema was refreshed.
- Updated navigation.json and seed_navigation.py in backend/kernel/accounts/management/commands
  and backend/kernel/rbac/policy.py. The leave-only seed places Leave Type Master, Leave
  Policy and Holiday Calendar under Core Master Setup and orders 18 operational entries.
  Existing standard rows retain IDs and direct grants. HR visibility checks remain in place.
- Updated docs/HRMS-PHASE-6-LEAVE.md and docs/memory/README.md. Kernel Ruff lint and
  formatting and both HRMS and web TypeScript checks passed. Routes remain unchanged.
- Owner to preview inherited action changes, apply the seed, repeat the preview and
  verify role visibility in the browser. No database or browser checks by the agent.

## 2026-12-31 | ASMEP-GLOBAL-UI-002 through 007

- Updated frontend/packages/ui/src/DateControl.tsx and index.tsx, the web route map,
  HRMS routing, format helpers, forms and pages. Shared inputs use DD-MM-YYYY and submit
  ISO values. Browser-local dates and server-local dates can differ near midnight.
- Shifts now opens /hrms/shifts with the existing HR-only shift manager. The legacy
  settings route remains available. No new scheduling features were added.
- Updated backend/modules/hrms/services for historical dates, direct joining and employee
  imports. Expected pre-onboarding dates remain eligible for future dates. Completion
  years refer to completed education. Updated offer and appointment context dates and
  leave export formatting. Verify date cells, templates and downstream export consumers.
- Added boundary tests in backend/modules/hrms/tests/test_onboarding_profile.py.
  HRMS Ruff lint and formatting (262 files) and both TypeScript checks passed.
- Owner verification pending for isolated HRMS tests, browser entry, picker limits,
  roles, rendered documents and reports. Other modules and unreviewed report renderers
  have no application-wide verification. No database, migration or source control actions.

## 2027-01-01 | ASMEP-LVE-004-YEAR-FIX

- Owner reported 547 passed, one failed, four skipped in the full HRMS run.
- The failure used hardcoded year 2027 in test_balances_visibility. Employee fixture
  setup allocates the current year's balance during employee creation, so on 2027-01-01
  the endpoint correctly returned zero new balances.
- Updated backend/modules/hrms/tests/test_leave.py to allocate the next dynamic year.
  Production allocation logic was unchanged.
- Ruff lint and format checks passed. Runtime test remains owner verification because
  the system shell has no pytest executable.
- Owner reran the full HRMS suite with the project environment. Result was 548 passed,
  four skipped and 110 existing JWT warnings in 103.24 seconds.

## 2027-01-01 | ASMEP-PAY-FULL-IMPLEMENT

- Added payroll workflow models and draft migration 0031 after 0030 under backend/modules/hrms.
  Eleven models cover versioned rules, revisions, inputs, loans, monthly runs, snapshots,
  decisions and payments. SalaryStructure, SalaryComponent and Payslip remain in use.
- Updated HRMS services, selectors, API, access and payroll tests. Added company periods,
  offer import, calendar-day segments, cutoff review, attendance locks, adjustments,
  cash claims, loan recovery, reviewed publication, PDF generation and bank matching.
  Publication now requires a reviewed and independently approved run.
- Updated backend/kernel/rbac/policy.py and kernel account navigation with --payroll-only.
  Existing ctc code retained. Updated frontend/apps/web/src/config/routes.ts and HRMS
  screens, hooks and schemas. Checked all 12 master and 23 operational route mappings.
- Updated the Phase 7 guide, implementation plan, tracker and memory. Shared rule and
  input records replace separate tables for each category. No automated statutory rate
  sourcing, annual tax engine, direct transfers or government submission. Manual arrears
  and advisory cutoff require Finance and HR review.
- Ruff lint and formatting passed for kernel, HRMS and config (329 formatted files).
  HRMS and web TypeScript checks passed. The earlier 548-pass result predates payroll.
  No database access, migrations, pytest, seed, API generation, browser, payment,
  document rendering or source control actions by the agent.
- Follow [owner verification](../HRMS-PHASE-7-PAYROLL.md#owner-verification). Review
  migration state, role grants, converted CTC, proration, cutoff, tax rules, bank
  formatting, duplicate protection, concurrency, legacy drafts and published totals.

## 2027-01-01 · Payroll owner evidence before compliance

- Owner reported clean Django checks, no migration drift, strict schema validation
  exit 0, 24 targeted passes and 565 HRMS passes. Four skips require PostgreSQL row
  locks or Poppler. The suite reported 110 JWT test key warnings.
- Owner applied and verified 0031, seeded both payroll groups and confirmed a clean
  follow-up preview. Schema and API client generation succeeded. Both TypeScript
  commands showed no diagnostics. Browser, payment, PDF and Finance checks remain open.

## 2027-01-01 · ASMEP-POL-FULL-IMPLEMENT

- Added 16 tenant models and migration 0032, shared command validation, scoped selectors,
  audited workflows, encrypted evidence, 22 API paths, 10 masters and 22 operational
  routes. Updated navigation and role checks. The scoped seed preserves the four
  existing destinations. Employee creation and activation check published audiences.
- Added compliance API, permission, calendar and document checks in test_compliance*.py.
  Agent verification passed Ruff lint and format (359 files), HRMS and web TypeScript.
  No database access, migration execution, runtime tests, navigation seeding, schema
  regeneration, browser, PDF rendering or source control operations by the agent.
- Follow the [owner checklist](../HRMS-PHASE-9-COMPLIANCE.md). Verify D08, selected
  roles, audience refresh, chair handover, revocation, evidence handling, dates and exports.
  Notifications are internal. No external reporting or automatic employment actions.
- Performance remains on hold. Continue with Employee Engagement after compliance,
  then Exit and Full and Final Settlement.

## 2027-01-01 · ASMEP-ENG-001-AUDIT-FULL

- Owner reported clean Django and migration checks, strict schema validation,
  54 compliance passes and 619 total HRMS passes. Four skips require PostgreSQL
  row locking or Poppler. The test run reported 110 JWT key length warnings.
  Migration 0032 was applied and listed. The scoped seed covered ten masters and
  22 operational entries. The repeat preview showed no changes. Schema generation,
  client generation and both TypeScript checks completed. Browser, permissions,
  POSH access, document rendering, exports and D08 acceptance remain open.
- Reviewed the approved HRMS inventory, keyword matches, guides, planning documents,
  navigation, kernel policy and web configuration. Four menu labels exist.
  The eight planned engagement records and related workflows remain pending.
  See the [audit and delivery sequence](../HRMS-IMPLEMENTATION-TRACKER.md#phase-10-engagement-audit).
- Updated docs/memory/README.md, docs/memory/WORKLOG.md and
  docs/HRMS-IMPLEMENTATION-TRACKER.md. Record one chained command per backend
  and frontend handoff. No application edits, database access, runtime checks,
  source control operations or direct workbook inspection during this audit.
- Next plan engagement budgets, events and expenses. Confirm D08 and optional
  additions. Performance stays on hold. Exit and settlement follow engagement.

## 2027-01-02 · ASMEP-ENG-FULL-IMPLEMENT

- Implemented Phase 10 in backend/modules/hrms, kernel RBAC and navigation,
  frontend/features/hrms/src and frontend/apps/web/src/config/routes.ts.
  Added 0033_employee_engagement, 23 tenant models, 22 API paths and 27 screens.
  Kept the four original labels. The new scoped seed does not provision accounts.
- Shared services cover budget versions, monthly phasing, event participation,
  expense controls, employee communications, surveys, recognition and welfare.
  Shared workspace forms and three test files group related flows.
- Updated the implementation plan, tracker, memory and Phase 10 guide. Ruff lint,
  format (385 files), HRMS TypeScript and web TypeScript passed. The 619 passing
  HRMS tests predate this implementation. No agent database, runtime test, seed,
  migration execution, browser, document rendering, API generation or Git operations.
- Use the [owner checklist](../HRMS-PHASE-10-ENGAGEMENT.md#owner-verification).
  Verify D08, workbook values, selected grants, privacy, concurrency, export layout,
  the migration and both menu groups. No direct transfer or payroll posting.
  Performance stays deferred. Exit and settlement follow engagement.

## 2027-01-02 · ASMEP-EXIT-001-AUDIT-FULL

- Owner reported clean Django and migration checks, 83 engagement passes, 702 HRMS
  passes, four skips (two PostgreSQL locking and two Poppler) and 110 JWT key warnings.
  Migration 0033 was applied and listed. The scoped seed completed both groups and
  the repeat preview listed no changes. Strict schema, API client and both frontend
  typechecks completed. Browser, grants, workbook, exports and privacy remain open.
- Reviewed approved documents, HRMS inventory and keyword results, route mapping,
  RBAC, seed manifest and PMG interface. Existing direct offboarding needs alignment
  with the approved departure date. Reconcile payroll closing before settlement.
- Updated docs/memory/README.md, docs/memory/WORKLOG.md and
  docs/HRMS-IMPLEMENTATION-TRACKER.md. No application edits, runtime tests, database,
  source control, external research or statutory validation. Preserve one chained
  command per backend and frontend handoff.
- Next is ASMEP-EXIT-FULL-PLAN. See the [Phase 11 audit](../HRMS-IMPLEMENTATION-TRACKER.md#phase-11-exit-audit).
  Resolve D08, timing and settlement ownership. Performance stays deferred.

## 2027-01-02 · ASMEP-EXIT-FULL-IMPLEMENT

- Added 24 models in migration 0034, nine masters, 33 operational destinations,
  scoped navigation, exit APIs, scheduled closure processing and settlement controls.
  Added workflow and calculation tests, shared frontend components and the
  [Phase 11 guide](../HRMS-PHASE-11-EXIT.md).
- Ruff lint and formatting across 411 files and both TypeScript checks passed.
  The prior 702 passes predate Exit. No agent runtime tests, database operations,
  seed execution, API generation, browser checks or source control operations.
- Owner verification must cover grants, privacy, PDF rendering, concurrent decisions,
  payroll reconciliation, policy assumptions and closure scheduling. No automatic
  bank transfer or PMG ownership transfer. Keep grouped owner commands.

## 2027-01-02 · ASMEP-HRMS-FULL-AUDIT-002

- Owner reported 140 Exit and 842 full HRMS passes, four environment skips and
  110 JWT warnings. Migration 0034 applied. Scoped seed and repeat preview,
  strict schema, API client and both TypeScript checks completed.
- Added the [audit](../HRMS-FULL-AUDIT-002.md) and updated the tracker and handoff.
  Five priority findings cover zero-net slips, reviewed leave cash, final salary,
  payment correction and closure timing. Start with ASMEP-HRMS-FIX-001.
- Documentation only. No agent runtime tests, database, browser or Git actions.
  Validate business rules, grants, browser workflows and concurrency separately.

## 2027-01-02 · ASMEP-HRMS-FIX-001

- Published payslips require closed company periods, including earlier months.
  Zero-net slips no longer require a bank transaction. Other amounts require a match.
- Pending and reviewed leave claims block settlement. New confirmed claims and
  approvals stop after payment starts or settlement closes. Rejection remains available.
- Added service and API regressions. Ruff lint and formatting passed across HRMS.
  The owner must run database-backed tests. No migration, contract or UI change.
  Review historical payslips without matching closed periods before rollout.

## 2027-01-02 · ASMEP-HRMS-FIX-002

- Owner reported FIX-001 Django checks, migration drift and schema checks completed,
  196 focused passes, 846 HRMS passes, four environment skips and 110 JWT warnings.
- Shared salary logic now covers both payroll and the unpaid final month. Final
  settlement reserves approved month inputs, recovers outstanding principal once
  and posts selected comp-off credits at settlement closure.
- Added service and API regressions. Ruff lint and formatting passed for 362 files.
  No agent runtime tests, database actions, schema generation or Git operations.
  Confirm live policy applicability, comp-off and prior payments with Finance.
  Pending payment correction remains a separate task.

## 2027-01-02 · ASMEP-HRMS-FIX-003 and FIX-004

- Added payment rejection, reserved reference checks and replacement coverage.
- Blocked closure during withdrawal review and allowed decisions after cutoff.
  Added closure identifiers and due dates to blocked command output.
- HRMS Ruff lint and format checks passed across 362 files. No runtime tests,
  database actions, scheduler execution, schema generation or UI checks.
- Owner to verify payment and closure races, revoked grants, report reassignment
  and overdue access monitoring. FIX-005 report and route decisions remain open.

## ASMEP-HRMS-FIX-005

- Filtered Payments exports by paid date and added Excel regression assertions.
- Linked Reports entries for Attendance, Payroll and Attrition to existing screens.
- Ruff lint and formatting passed for HRMS (362 files). No database, browser
  or TypeScript checks ran. Headcount, Management Reports and Geo-fencing
  still need confirmed destinations.

## ASMEP-UI-001A and ASMEP-UI-001B

- Reviewed the frontend guide, package manifests, route mapping, SidebarMenu
  and HRMS route registration. Inventoried web, shared UI and reference files.
- The proposed modules.config.ts path was missing. Located modules.config.js
  in frontend/apps/web/src/config. Its contents have not been read.
- SidebarMenu supports expansion and selected styling. Child anchors use # and
  intercept clicks. Unknown destinations fall back to /. Verify actual links,
  active state, role filtering and direct navigation before changing behavior.
- Next review the menu config, masters, shell, OnboardingReview and UI references.
  Check company and dynamic joining routes before labeling any screen missing.
- Documentation only. No runtime, browser, TypeScript or database checks.

## ASMEP-UI-001C

- Reviewed modules.config.js, masters, App, layout, sidebar, header, switcher,
  page title, portal styles, tokens, onboarding routes and both UI references.
- Company Master and all five dynamic joining routes are registered. The static
  HRMS menu has no module code and uses Reports & Analytics. FIX-005 checks
  code HRMS and parent Reports. Attendance and Attrition fall back to the
  dashboard and Payroll opens salary in this configuration.
- Static child entries without explicit destinations: HRMS 19/67, PMG 13/14,
  Procurement 16/16 and Engineering 21/21. Global has ten route mappings.
  Assigned menus come from useNavigation and may differ. Mechanical is absent
  from the static Engineering menu. Do not infer permissions from these counts.
- Accordion and module switching exist. Prioritize real sidebar links, explicit
  unavailable states, breadcrumbs and keyboard support. The preview and tokens
  use green and gradients. Tokens also define dark mode. Follow frontend/AGENTS.md
  for the current palette and typography when implementing changes.
- Only memory changed. No browser, runtime, role or TypeScript verification.
  Next compare assigned and fallback navigation before changing route resolution.

## ASMEP-UI-002A

- Reviewed RoleSwitcher, AppLayout, SidebarMenu, route and master mappings,
  static modules, App routes and package scripts. No API request was made.
- Assigned navigation uses /api/access/navigation/ keyed by assignment. Core
  master filtering keeps codes aligned with labels but can leave empty groups.
  Role changes clear the query cache and reload the root. Static menus use
  names without codes. Actual tenant labels and grants remain unverified.
- UI-002B proposal under frontend/apps/web/src: resolve Reports and Reports &
  Analytics for HRMS in config/routes.ts. Preserve code-based masters. Separate
  missing destinations from dashboard navigation in components/AppLayout.tsx.
  Pass resolved paths through components/Sidebar.tsx to components/SidebarMenu.tsx.
  Use router links with selection state and aria-current. Mark unmapped items
  unavailable. Preserve role filtering and avoid creating new permissions.
- Verify assigned and static menus, shared destinations, role changes, direct
  links and browser history. Web typecheck script uses tsc -p . No typecheck,
  browser, database or runtime checks ran. Only memory files changed.

## ASMEP-UI-002B

- Updated config/routes.ts and components/AppLayout.tsx, Sidebar.tsx and
  SidebarMenu.tsx under frontend/apps/web/src. HRMS Reports and Reports &
  Analytics resolve Attendance, Payroll and Attrition for code or name fallback.
- Sidebar links use React Router with selection state and aria-current.
  Unmapped entries display Unavailable without a link target. Explicit module
  switching still opens the dashboard. No changes to role grants or filtering.
- Passed pnpm --dir frontend --filter @platform/web exec tsc -p . --noEmit.
  No browser or database checks. Verify role changes, history, new tabs and
  direct URLs. A fresh tab lacks selection state, so shared paths can select
  the first matching menu. Attrition opens the Exit Reports selector.

## ASMEP-UI-003

- Updated Sidebar, SidebarMenu, AppLayout, Icon and portal.css. Search filters
  the current module's visible labels, expands matches and retains source indexes.
  Empty groups are hidden. Unmapped entries retain an Unavailable label.
- Desktop collapse uses CSS :has(). At 760px and below the sidebar starts closed
  and closes on navigation. Escape clears a search or collapses the sidebar.
  Sidebar styles use Arial and the approved palette. Global theming is unchanged.
- Passed pnpm --dir frontend --filter @platform/web exec tsc -p . --noEmit.
  No browser or database checks. Verify keyboard focus, mobile scrolling,
  collapse widths, search with role changes and unavailable items in a browser.

## ASMEP-UI-004 and ASMEP-UI-005

- The owner rejected the proposed UI-004 design. No redesign was implemented.
  Keep it on hold pending new instructions. UI-005 covers styling only.
- Compared frontend/AGENTS.md with eight stylesheets. Web tokens.css declares
  green, gradients, translucent colors and dark themes. portal.css uses a navy
  header, legacy fonts and accent tokens. features.css also uses Montserrat and
  accent tokens. global.css introduces status colors. account.css includes
  gradient and green fallbacks, translucent colors and Montserrat.
- Shared UI styles.css uses the approved palette but applies the footer tint
  to sidebar headings and links. Shared and web root variables overlap.
  No direct color or font changes identified in forms.css or required.css.
- Next propose coordinated CSS changes to those six files. Preserve layout,
  controls and routes. Verify focus, selected states, messages and contrast
  on desktop and mobile. Only memory files changed. No visual or runtime checks.

## ASMEP-UI-005B

- Updated web tokens.css, portal.css, global.css, features.css, account.css
  and shared UI styles.css. Applied Arial, a grey header and white page
  backgrounds. Replaced gradients, dark theme rules and extra status colors.
  Legacy --green and --grad variables now resolve to solid navy.
- Kept footer tint for footer text. No component, routing or permission changes.
  The rejected UI-004 redesign remains on hold.
- Passed pnpm --dir frontend --filter @platform/web exec tsc -p . --noEmit.
  TypeScript does not validate CSS rendering. Verify login, role selection,
  status messages, keyboard focus, dialogs and mobile text wrapping in a browser.

## ASMEP-UI-005B partial rollback

- Restored pre-UI-005B header, dashboard, main content, account and theme
  styling. Restored the shared page background while keeping sidebar navigation
  and login-specific text colors unchanged. Preserved sidebar search, menu
  and submenu styles, including the scoped border and active state colors.
- Web TypeScript passed with pnpm --dir frontend --filter @platform/web exec tsc -p . --noEmit.
  No browser checks. Verify the sidebar alongside restored light and dark
  theme rules on desktop and mobile. UI-004 remains on hold.

## ASMEP-UI-006A

- Reviewed the two supplied dashboard references and approved source inventory.
  AppLayout stores the selected module at / and currently renders AssignCard
  and Calendar for all modules. Branch there using the authorized current module.
- HRMS needs greetings, quick actions, four summaries, weekly attendance,
  pending decisions and seven upcoming days. Registered routes include attendance,
  web punch, regularizations, leave requests, holidays, interviews and engagement
  calendar. Counts, biometric freshness and cutoff fields remain unverified.
- Global needs user, role, module and login summaries, an access matrix, alerts,
  hierarchy, mapping and audit activity. Preserve manage_access, active assignment,
  submenu actions and matrix checks. Sessions alone cannot establish failed
  logins, lockouts or MFA. Verify access-dashboard scope before considering reuse.
- Avoid loading all user pages for totals. Never use sample metrics or personal
  records from the images. Next inspect hooks and backend access sources.
  No application edits, live API calls, browser checks or database access.

## ASMEP-UI-006B

- Reviewed HRMS hooks, views, report selectors and kernel session, policy and
  audit sources. Attendance registers include status and late flags. Web punch
  alternates check-in and check-out. Confirm current state before offering it.
  Leave and regularization decisions use existing services. Respect celebration
  privacy preferences. Biometric freshness and payroll cutoffs remain unverified.
- HRMS access-dashboard is admin-only and counts employee logins, HRMS roles
  and scoped grants. It cannot establish Global user counts or failed logins.
  No confirmed 24-hour failure, lockout or MFA source in reviewed files.
- Owner wants only "Role Management" shown for the Global parent. Proposed
  SidebarMenu display alias for static and assigned menus, retaining the raw
  parent for routing, search and selection. No permission or data changes.
- Next implement module-specific dashboard rendering with authorized sources.
  No application edits, live API requests, database operations or tests.

## ASMEP-UI-006C

- AppLayout selects HrmsDashboard or GlobalDashboard at the root. Other
  modules retain the calendar. SidebarMenu changes only the Global display
  label. Added DashboardCards, hooks/useDashboard.ts and styles/dashboard.css.
- HRMS uses company or personal attendance and visible leave requests. The
  weekly chart counts present records excluding holidays and weekly days off.
  Leave counts and the decision queue do not include attendance corrections.
  Check-in and decisions link to existing screens. Verify status values, scope,
  company timezone, month boundaries and actual grants before rollout.
- Global uses authorized access resources. The table shows configured view
  rules, not effective scope. Role counts use active non-revoked mappings.
  Failed login, lockout and MFA totals remain unavailable. No sample data.
- Pending: direct action integration, upcoming birthdays, interviews and payroll
  dates, live biometric status, Global security metrics and effective scope.
  Review large assignment and permission lists for server-side aggregation.
- Passed pnpm --dir frontend --filter @platform/web exec tsc -p . --noEmit.
  Browser layout, role switching and live API responses remain unverified.
  No database, backend or contract changes.

## ASMEP-UI-006D

- Updated GlobalDashboard.tsx and dashboard.css. Reduced card padding,
  matrix text size, badge spacing and row heights only on the Global dashboard.
  Kept the matrix description as its accessible name. Renamed the Roles card,
  corrected singular and plural wording, and formatted activity labels.
- Missing summary values display zero with loading or unavailable text.
  The failed login zero is a placeholder until a data source is connected.
- Web TypeScript passed. Verify actual card heights, narrow screen table
  scrolling and audit labels in a browser. HRMS and permissions were unchanged.

## ASMEP-UI-006F-A

- Attendance uses the selected company but the dashboard leave request omits
  company and only fetches the current year. The leave selector supports company
  filtering. Align query keys, holiday data and year boundaries. Visible pending
  requests do not establish decision authority. Check the current stage and
  server permissions. Regularizations support status filtering within team scope.
- Global counts currently check active and revoked flags only. Kernel assignments
  also check role status, valid_from and expires_at. Verify exposed fields and
  effective policy before showing scope or unmapped menu totals.
- Celebration selectors respect employee preferences. Interviews support panel
  scope. Payroll cutoff depends on the active company calendar. Verify endpoint
  payloads and grants before integrating. No confirmed failed login, lockout or
  MFA source in the reviewed files. Do not interpret the placeholder as a count.
- Next inspect kernel/accounts access API and selectors plus HRMS action and
  calendar views. Only memory changed. No runtime, API, database or Git access.

## ASMEP-UI-006F-B

- Global assignment responses include role, user, scope, valid_from, expires_at,
  is_active and revoked_at. Role responses include is_active. Match directory
  filtering before counting distinct users per role and seven-day expirations.
  Configured rules alone do not prove effective access. The reviewed endpoints
  do not establish failed login, lockout or MFA totals.
- Web punch is a self-only alternating POST. Leave and regularization decisions
  accept a note and use separate approve and reject actions. The shared decision
  guard excludes self. Verify service stage checks and serializer requirements
  before enabling direct actions. Do not infer authority from visible requests.
- Leave workspace uses GET. Engagement and payroll hooks use POST with read
  operations. Confirm calendar response fields and company filters. Keep panel
  interviews separate from recruitment-wide schedules.
- Source review only. No live API, browser, database, application edits or tests.

## ASMEP-UI-006F-C

- Updated useDashboard.ts and GlobalDashboard.tsx. Only active roles appear
  in the role total, matrix and user breakdown. Count distinct users per role
  across active, unrevoked assignments that have started and have not expired.
- Count each qualifying assignment expiring in the next 168 hours, including
  the upper boundary. Recheck cached dates every minute using the browser clock.
  Audit rows show the actor when returned. No role or permission writes.
- Web TypeScript passed. Live counts, browser display and time boundaries
  remain unverified. No backend, database or dependency changes.

## ASMEP-UI-006F-D

- Updated HrmsDashboard.tsx, useDashboard.ts and dashboard.css. Personal punch
  history is refreshed before confirmation. The server alternates punches.
  Verify concurrent device punches and company midnight before release.
- Leave and attendance decisions prompt for a note and use the existing APIs.
  Returned leave and self requests are excluded. The pending list uses visible
  requests, not a guarantee of approval authority. Server stage checks remain
  authoritative. Correction matching depends on the leave workspace roster.
- Selected company filters the leave workspace. Extended the seven-day range
  over year end. Connected holidays, authorized celebrations and payroll cutoff
  for the selected company. Interview schedules remain links pending verification
  of date fields. Today's open incomplete punches count toward presence.
- Web TypeScript passed. No runtime API, browser, database or mutation tests.
  Verify response shapes, manager-only permissions, company switching, attendance
  percentages, calendar boundaries and approval rejection paths with the owner.

## ASMEP-UI-006E

- AppLayout displays Role Management without the RBAC suffix in the Global
  breadcrumb. The original navigation key, routes and permissions are unchanged.
- Web TypeScript passed. No browser verification.

## DOC-002 through DOC-010

- Preserved earlier entries in place. UI-006E occurred before UI-006F-A through
  D despite its position here. Undated historical entries retain their task IDs.
- ASMEP-001/002 reviewed handoff notes and the file inventory. ENV-001/002
  located repository-local Ruff and confirmed static checks. Earlier PMG,
  Procurement and Disciplines reviews are summarized in the module tracker.
- DOC-002/003 updated resume guidance, HRMS planning, tracker, audit and Exit
  rules. DOC-004/005 aligned Global guidance and documented dashboards and UI decisions.
- DOC-006/007 added project status, roadmap and module evidence. DOC-008/009
  added schema inventory limits, stack notes and AI behavior. DOC-010 added
  the acceptance checklist. Start at [project status](../PROJECT-STATUS.md).
- Documentation scope only. No application tests, live schema inspection,
  database operations or deployment. Owner verification remains open.

## ASMEP-RBAC-001

- Reviewed Organization Flow.pdf and Reporting Structure.pdf using layout
  text extraction. Both are single-page documents. The reporting table has
  31 positions across CEO and L1 through L5, with counts 1, 9, 4, 8, 5 and 4.
  Use explicit reporting lines rather than inferring authority from levels.
- Navigation activation provisions EMPLOYEE and SUPER_ADMIN. The eight
  legacy role choices are separate. AccessRole names and codes are unique
  per tenant. Existing database contents were not inspected.
- Review seed_hr_masters.py before adding catalog entries. Preserve system
  roles, permissions, existing assignments and employee reporting data.
  Do not infer grants from job titles. No seed executed or source edited.

## ASMEP-RBAC-002

- Owner confirmed that multiple designations may share an access role.
  Never derive grants from titles, grades or reporting lines alone.
- Reviewed kernel roles, assignments and HR masters. Designation names are
  tenant-wide. Department and grade codes are company scoped. Employee stores
  grade, designation, department and reporting manager separately.
- seed_hr_masters imports the catalog from services/master_catalogue.py.
  Its numeric grade parser cannot handle CEO. Confirm existing codes and
  level meanings before adding entries. Review master_data.py for validation.
- No confirmed model change for shared roles. PDF-to-catalog differences
  remain unverified. No application edits, seed runs, tests or database access.

## ASMEP-RBAC-002B

- Reviewed master_catalogue.py, master_data.py and seed_hr_masters.py.
  The source contains 21 departments, 70 designations and 12 grades.
  Four PDF titles match directly. CEO, Junior Architect and HR Executive
  are likely aliases. Of 24 remaining labels, two senior structure drafting
  titles may overlap. Confirm before merging. No employee records were copied.
- Electrical matches directly. Review HR and Structure as aliases. Executive
  Office, Business Head Team, PMC - Chennai and Planning need explicit mapping.
  The seed already groups eight departments under Engineering.
- Grade levels derive from the numeric part of G01 through G12. Keep these
  stable. Treat CEO and L1 through L5 as separate reporting classifications
  pending owner mapping. Do not derive access grants from grade or designation.
- Catalogue comparison only. Live duplicates and installed rows are unknown.
  No application edits, database operations, tests or seed execution.

## ASMEP-RBAC-003A

- Updated master_catalogue.py and seed_hr_masters.py to use the six PDF
  grades CEO, L1, L2, L3, L4 and L5 with explicit ranks 1 through 6.
  Grades remain independent of permissions and employee reporting links.
- Existing records are unchanged. If G08 Manager exists, name matching will
  flag L2 Manager as a conflict and preserve the original. Owner to review
  the company-specific dry run and reconcile legacy grades before rollout.
- HRMS Ruff lint and formatting passed for 362 files. No seed, dry run,
  database-backed tests or migration executed.

## ASMEP-RBAC-003A-01

- Changed L1 through L5 to L01 through L05 in the grade catalogue and rank
  mapping. CEO, grade names and ranks are unchanged.
- HRMS Ruff lint and formatting passed for 362 files. No seed or database
  operations ran. Review legacy code conflicts before rollout.

## ASMEP-RBAC-003B

- Preserved 70 catalogue entries and added 23 in master_catalogue.py.
  Both senior structure drafting labels use SR_DRAFT_STR at L03.
  Seven existing and 23 new titles map to CEO and L01 through L05.
- seed_hr_masters.py sets the numeric designation level from the mapped rank.
  Unmapped titles retain default behavior. Known aliases and mismatched levels
  trigger conflict review without rewriting existing records. Review these
  results in an owner-operated company dry run before rollout.
- HRMS Ruff lint and formatting passed for 362 files. No runtime tests,
  database access, migration, seed execution or access role changes.

## ASMEP-RBAC-004

- Added EXO (Executive Office), BHT (Business Head Team), PMC and PLN
  (Planning) to master_catalogue.py. Management remains separate from EXO.
  Retained STR, ELE and HR and all eight Engineering children.
- The existing seed command reads the catalogue directly. No command change,
  department head assignment, employee mapping or Chennai location change.
- HRMS Ruff lint and formatting passed for 362 files. No database access,
  seed execution or runtime tests. Company-specific conflicts remain unverified.

## ASMEP-RBAC-005

- Added organization_roles.py and seed_organization_roles.py in kernel accounts.
  The command previews or creates missing non-system roles, preserves conflicts
  and audits inserts. It does not grant permissions or assign users.
- Updated modules.config.js, SidebarMenu and AppLayout for Attendance Management.
  Kept the Shifts child and original assigned menu identity. The manifest path
  backend/kernel/accounts/management/commands/navigation.json was identified
  but its contents were outside the approved read and edit scope.
- Updated both Global guides. Accounts Ruff lint and format checks passed
  across 13 files. Web TypeScript passed. No runtime, browser, database or
  tenant preview checks. Verify repeat runs and conflicts before rollout.

## ASMEP-RBAC-005A

- Confirmed one legacy attendance parent in navigation.json. The previously
  reviewed seed_navigation.py uses slugify(label) for parent lookup while
  attendance-only updates and Shifts and Geo-fencing moves expect the old key.
  A label-only edit would break that lookup. No manifest or seed changes made.
- Next preserve the stable parent code for full and scoped seed paths and
  update the display label together. No database or runtime checks.

## ASMEP-RBAC-005B

- Updated navigation.json and seed_navigation.py together. Full and scoped
  attendance paths retain attendance-shift-management for the new label.
  Legacy parent labels are updated in place with audit logging on apply.
  Conflicting matches stop the command. Shifts and Geo-fencing keep their target.
- Accounts Ruff lint and format checks passed across 13 files. No database
  action or seed preview executed. Owner to verify full and attendance-only
  previews, retained IDs and grants, child mappings and repeat behavior.

## ASMEP-RBAC-005C | 2027-01-02

- Owner reported 4 departments created and 21 skipped, 32 roles created and
  2 unchanged, Attendance Management navigation ready and Django checks clean.
- Owner previews showed 5 missing grades and 23 missing designations.
  G08 Manager conflicts with L02. ENG, ENG_MGR and HR_MGR lack company and
  code. PIP_DES, ARCH and BIM_MODEL need level 5, JR_ARCH level 6, HR_HEAD
  level 2 and HR_EXEC level 4 from the previous default of 1.
- Added reconcile_hr_masters with default preview, scoped lookups and audited
  transactional updates via master_data. Explicit --apply updates eligible
  rows even when other conflicts remain. Missing rows are left for seeding.
- Owner to review --dry-run first. Confirm ownership before --adopt CODE and
  grade dependencies before --convert-manager. Visible reverse references
  block these repairs. Check hidden records and external code references
  separately. Other legacy grades remain unchanged.
- HRMS Ruff lint and format passed across 363 files. No database execution
  or runtime tests by the agent. Owner to verify repeat previews, stable IDs,
  audit entries and remaining conflicts before seeding.

## ASMEP-FIX-006 | 2027-01-02

- Owner applied six designation repairs. Repeat preview showed 67 unchanged
  designations, three blocked and 23 missing. One grade blocked and five missing.
- Updated payroll_master.py to use a union in isinstance. Local HRMS Ruff
  lint and format passed across 363 files. No runtime tests or Git actions.
- Two of three import contracts passed. exit_management and exit_clearance
  use ID-based calls to modules.pmg.interfaces. The contract is absent from
  backend/pyproject.toml. Review backend/.importlinter after approval.

## ASMEP-FIX-006A | 2027-01-02

- Added two exact ignored_imports entries in backend/.importlinter for
  modules.hrms.selectors.exit_management and modules.hrms.services.exit_clearance
  to access modules.pmg.interfaces. Direct PMG internal imports remain restricted.
- lint-imports --no-cache checked 512 files and 1624 dependencies. All three
  contracts passed with two explicit exceptions and no warnings. No application
  changes, runtime tests or Git actions in this step.

## ASMEP-ARCH-001A and ASMEP-ARCH-001B

- Static scan found two direct HRMS imports of PMG interfaces in exit_management
  and exit_clearance. FIX-006A exceptions still exist and must be removed.
- Dynamic consumers include HRMS master_data and profile_service for project
  validation, workspace for project options and PMG project_service for HRMS
  link validation. Review kernel accounts and RBAC settings callbacks separately.
- Proposed design uses typed project and workforce contracts in the kernel.
  Each app registers its own provider in AppConfig.ready without database reads.
  Preserve tenant scope, branch checks and existing option pairs. Reject missing
  or conflicting providers. Keep event registration separate.
- Inspection and memory only. Implementation, guide changes, prevention checks
  and verification remain pending. No database or runtime tests.

## ASMEP-ARCH-001C

- Added typed Projects and Workforce contracts and a provider registry.
  HRMS and PMG register their module-local functions at startup. Missing
  providers fail on lookup and conflicting registrations raise an error.
- Converted exit project options and handover checks, location and employee
  project validation, workspace options and PMG workforce validation.
  Removed three settings paths and both import-linter exceptions.
- Updated both agent guides to prohibit direct and dynamic cross-module
  imports and linter exceptions. Kernel and module Ruff checks passed
  (466 formatted files). Import-linter checked 518 files and 1636 dependencies
  with three contracts kept and no exceptions.
- Owner to verify startup, dropdowns, branch and tenant isolation, project
  validation and handovers. No runtime tests or database actions performed.
  Static import checks do not cover arbitrary dynamic imports. A dedicated
  prevention check and separate review of accounts/RBAC callbacks remain open.

## ASMEP-ARCH-001E

- Added a local pre-commit policy check and seven database-free regression
  tests. Updated both agent guides. No GitHub Actions changes.
- Scans kernel and module Python imports, common dynamic loaders, five kernel
  callback paths in base settings and both spellings of import-linter exceptions.
  Shared discipline registry access remains valid. Peer discipline imports fail.
- Source scan, unit tests, Ruff lint and formatting passed. Import-linter kept
  all three contracts across 518 files. No Git, database or app runtime checks.
- Owner to verify the installed hook. Runtime indirection, settings overrides
  and callback internals need separate review. Keep discipline names in sync.

## ASMEP-FIX-007 | Rebase conflict resolution

- Retained recruitment checks and later HRMS implementation records. Restored
  the incoming permission branches, HRMS URL entries and model exports where
  the other side of each code conflict was empty. Owner handles rebase and
  runtime verification. No Git or database actions by the agent.

## ASMEP-ARCH-001F | Documentation and static verification

- Owner reported FIX-007 rebase and push complete. Linked the new contract
  guide from both agent guides and the current handoff.
- No violations detected by the architecture scanner. Seven checker tests
  passed. Kernel and module Ruff lint passed and 466 files were formatted
  correctly. Import-linter checked 518 files and 1,636 dependencies with
  three contracts kept, zero broken and no configured exceptions.
- No application startup, database operations or Git actions by the agent.
  Provider behavior, tenant and branch isolation, callback overrides and
  installed hooks remain owner verification items.

## ASMEP-DOC-011 | Root README

- Shortened the repository map and consolidated repeated setup instructions.
  Added status links and a system diagram. Updated cross-module guidance to
  require kernel contracts or events. Retained recovery and rollout precautions.
- Reviewed against the approved documentation. Setup commands and link targets
  were not independently tested. No application, database or Git changes.

## ASMEP-DOC-011A | README project tree

- Checked the approved directory listings and replaced the short path table
  with an annotated tree of key folders and files. Kept the architecture
  diagram and removed the Operations and Development rules sections.
- Documentation only. No application tests or rendered preview performed.

## ASMEP-DOC-011B | README simplification

- Removed the architecture overview and diagram from the root README.
  Promoted Project tree to a second-level heading and preserved its contents.
