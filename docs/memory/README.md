# ASMEP project memory

Last updated 2026-12-31 · HRMS Phase 4 · REC-014 implementation, owner verification pending

After owner approval, read the authorized handoff entries. Never inspect Git or run a command to resume automatically.

## Current handoff

Resume with [REC-009 through REC-014 checks](../HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-010-through-rec-014).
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
| 4 | Employee information implemented locally, owner checks pending | [Recruitment, offers and onboarding](../HRMS-RECRUITMENT-TRACKER.md) |
| 5 | Pending | Shifts, attendance and corrections |
| 6 | Pending | Leave policies, ledger and attendance reconciliation |
| 7 | Pending | Compensation, payroll and payment reconciliation |
| 8 | Pending | Performance, reviews and increments |
| 9 | Pending | Policy acknowledgement, compliance and restricted cases |
| 10 | Pending | Engagement budgets and events |
| 11 | Pending | Exit, clearance and settlement |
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

Use concise Hinglish in chat and English for code and repository files. Keep paragraphs short, use clear spacing and prefer bullets or tables for lists. Avoid em dashes. All agents and sub-agents follow the [shared response rules](../../AGENTS.md#response-style).
