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
