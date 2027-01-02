# HRMS implementation plan

## Current delivery checkpoint

The phase sequence below is retained for planning. Implementation progressed
through Phase 11, settlement fixes 001 to 005 and HRMS dashboard UI-006F-D.
See the [implementation tracker](HRMS-IMPLEMENTATION-TRACKER.md) and
[verification checklist](TESTING-CHECKLIST.md). Finance, D08, browser and
runtime acceptance remain open. Performance and shift expansion remain deferred.

## Phase 11 update, 2 January 2027

[Exit and Full and Final Settlement](HRMS-PHASE-11-EXIT.md) covers case approval,
notice, handover, clearance, departure, settlement and documents. Source and static
checks are complete. Owner validation of D08, runtime behavior and deployment is pending.

## Earlier plan

17 December 2026 · Phase 0 baseline · Design review pending

Start with the [database gap analysis](HRMS-DATABASE-GAP-ANALYSIS.md) for model names, source fields and the ten proposed supporting schemas. The [v1.4 design](ASMEP-HRMS-Database-Design-v1.4.docx) defines the target concepts. The [workflow diagrams](sources/workflow/) describe user journeys. The [business documents](sources/business-documents/) supply form fields and policy examples. Where these disagree, record a decision before enforcing the affected behavior.

## Phase 0 delivery

- [x] Compare 147 specified tables with local Django models and separate the ten pending Core HR definitions.
- [x] Map 16 business documents and seven workflow images to data owners and acceptance cases.
- [x] Propose employee field requirements, relationship constraints, migration order and rollback checks.
- [x] Identify security boundaries, policy conflicts and decisions with responsible reviewers.
- [ ] Record stakeholder decisions below as each affected feature approaches implementation.
- [ ] Profile a sanitized staging snapshot before backfill. No live data was inspected in Phase 0.

Phase 1 is implemented locally. See the [access matrix](HRMS-PHASE-1-ACCESS.md) and [current progress](memory/README.md) for the handoff. Phase 2 is implemented and tested locally. See the [master rollout guide](HRMS-PHASE-2-MASTERS.md) and [implementation tracker](HRMS-IMPLEMENTATION-TRACKER.md). Staging verification and HR decisions remain open. Phases 3–12 remain planned. Existing functionality is the starting point. No production schema, policy or statutory formula is approved by this document.

## Release 1 workflow acceptance

| Source image | Required journey | Acceptance test |
|---|---|---|
| [1 Super Admin](sources/workflow/1_SuperAdmin.jpg) | Provision authorized administrator and open dashboard | A protected first-use flow allows the administrator to sign in. No shared default credential. Ordinary employees cannot access administrative functions. |
| [2 Super Admin](sources/workflow/2_SuperAdmin.jpg) | Manage masters, employee accounts, reset access, configure leave and finance | Check role and scope at each API. Log changes without credentials. Leave quantities and pay settings use their policy owners. Route GST and HSN/SSN labels for finance ownership review. |
| [1 Onboarding](sources/workflow/1_Onboarding.jpg) | Select or create vacancy, generate ID, attach candidate resume, schedule, notify and record interviews | Support selected, rejected, pending and additional rounds. Prevent duplicate applications and duplicate invitations on retries. |
| [2 Onboarding](sources/workflow/2_Onboarding.jpg) | Create or link employee, save photograph and documents, allocate employee number | Concurrent saves yield one unique number per hire. Internal applicants retain existing identity. |
| [3 Onboarding](sources/workflow/3_Onboarding.jpg) | HR searches employee and assigns letter, PF and ESIC forms | Only released versions and applicable forms appear on the intended dashboard. Record delivery once. |
| [4 Onboarding](sources/workflow/4_Onboarding.jpg) | Employee views/downloads letter and edits, saves, downloads and submits own forms | Another employee cannot fetch files by ID. Preserve submitted versions. Changes after verification require a new version. |
| [5 Onboarding](sources/workflow/5_Onboarding.jpg) | HR checks evidence, requests missing items and completes joining | Missing mandatory tasks block completion. Reminders stop after completion. Track verifier, timestamp, rejection reason and resubmission. |

Proposed sequence for external hires follows v1.4 section 2.3. Approve CTC, release offer, record acceptance and verification, then create or link the employee. Show the released offer again on the employee dashboard as in diagram 3. If HR chooses employee-first, define a restricted pre-join state and withdrawal cleanup before provisioning. Preserve the existing direct-hire path and explicitly decide which recruitment links can be null.

## Delivery order and exit criteria

Each phase includes schema, service, API, UI and tests for its accepted scope. Implement these as capabilities within the existing HRMS module. The proposed Django app labels in the DOCX are logical groupings.

| Phase | Work and prerequisite | Completion evidence |
|---|---|---|
| 1 · Access | Map User.role, AccessRole, EmployeeAccess and permissions. Implement expiring scoped assignments, deny-by-default checks, audit and account lifecycle. Add branch scope when phase 2 supplies branch IDs. | Self, team, company and tenant boundaries tested on list, detail, mutation, export and download. Unsupported scopes deny access. Payroll and POSH remain restricted. |
| 2 · Masters | Extend company, department, designation and location. Add branch, grade, employment type, status, document type, relationship, qualification and skill. Resolve project IDs through PMG. | Company-scoped codes unique, foreign tenant links rejected, referenced masters protected, inactive masters unavailable for new selections. |
| 3 · Employee | Implement official profile and supporting data from the crosswalk. Include encryption, bank, statutory, document and nominee capabilities from 05/07 early. | HR can save, resume, verify and search. Employee can edit permitted personal sections. Transfers and status changes preserve history. Legacy records reconcile. |
| 4 · Recruitment | Add vacancy, candidate, applications, rounds, panel, feedback, CTC, offer, checks and onboarding. Bring forward approved salary template references and statutory form versions. | All seven journeys above pass, including repeat submission, withdrawal and existing employee cases. |
| 5 · Attendance | [Attendance without mandatory shifts](HRMS-PHASE-5-ATTENDANCE.md), calendar, company and location policies, punches, corrections, overtime and monthly registers. | Test pairing, retries, role scope, grace boundaries and regularization. Defer production closing until Phase 6 reconciliation. Roster and overnight shifts remain optional future work. |
| 6 · Leave | [Leave management](HRMS-PHASE-6-LEAVE.md) implemented locally with policies, day parts, ledger, benefits, closing and attendance impact. | Verify concurrent spending, same-part overlap, reversal, locked periods and idempotent posting. Review legacy balances and confirm D06 before activation. |
| 7 · Payroll | [Phase 7 local implementation](HRMS-PHASE-7-PAYROLL.md) covers revisions, approved rules, locked inputs, runs, slips, payments and reconciliation. | Finance reconciles synthetic examples including mid-period changes, overtime and LOP. Separate calculation, approval and payment. Retry cannot pay twice. |
| 8 · Performance | Add cycles, plans, weighted goals, reviewers, rating scales and increments. | Freeze cycle inputs and publish a single approved salary revision per increment. |
| 9 · Compliance | [Local implementation](HRMS-PHASE-9-COMPLIANCE.md) covers publishing, acknowledgements, statutory submissions and restricted POSH cases. D08 and runtime checks remain open. | Reissue creates fresh acknowledgement. General HR and management reports cannot expose case data. |
| 10 · Engagement | [Local Phase 10 source](HRMS-PHASE-10-ENGAGEMENT.md) covers annual versions, phasing, participation, expenses and employee communication. | Verify D08, annual reconciliation, concurrent decisions, privacy, grants and browser workflows before rollout. |
| 11 · Exit | Track notice, handover, clearances, settlement, letters and access revocation. | One approved settlement version, confirmed last day, timed revocation and retrievable historical records. |
| 12 · Reports | Query authoritative records, validate filters, queue large exports and expire files. | Check access again at download. Reconcile headcount, payroll and attendance totals against signed cutoff definitions. |

## Decision register

Record owner, decision date, source version and outcome before enabling the affected behavior. These items remain open.

| ID | Owner and gate | Proposed handling until resolved |
|---|---|---|
| D01 | Engineering before migrations | Retain kernel UUIDs and tenant ownership. v1.4 proposes BigAutoField. Document the deviation in an ADR before introducing any incompatible ID scheme. Preserve built-in Django key types. |
| D02 | HR and security before access rollout | Confirm role matrix, assignment dates, scope combinations, delegated approvers, technical admin emergency access and expiry. Deny missing or ambiguous grants. |
| D03 | HR before employee cutover | Confirm company vs tenant code uniqueness, format, reuse, branch mapping, grade, legacy statuses, direct-hire requirements and ten supporting designs. Preserve original codes. |
| D04 | HR and privacy reviewer before collection | Confirm necessity, retention, field visibility, key management, private storage, signature method, conditional forms and photo handling. Defer sensitive extras. |
| D05 | Recruitment and Finance before offers | Approve vacancy chain, interview scales, candidate retention, CTC options, signatories, legal company name and employee creation sequence. |
| D06 | HR before time calculations | Resolve scanned policy dates, Saturday exceptions, grade flex, breaks, thresholds, quotas, geo radius, device policy, overtime, leave quotas, carry-forward, EL shortage and payroll cutoff. Test boundary minutes. |
| D07 | Finance before payroll | Confirm effective statutory sources, eligibility, rounding, taxation, proration, workbook discrepancies, payment file rules and separation of duties. Never execute workbook formulas as code. |
| D08 | HR and management before later releases | Confirm rating weights, salary eligibility, policy audience, POSH membership and retention, annual budgets, notice waiver, settlement approvals and report definitions with respective owners. |

## Migration and rollback procedure

1. **Baseline.** Check the actual migration graph including the local photo migration 0003. Take an authorized backup and rehearse restore in isolation. Capture per-tenant counts, missing links, duplicate codes, date conflicts, status counts and financial totals without copying sensitive values into logs.
2. **Expand.** Use new additive Django migrations. Add nullable references and supporting tables first. Keep legacy APIs operational. Seed stable lookup codes per owner with repeatable keys. Resolve cyclic references such as branch head after employee and branch exist. Never edit applied migrations.
3. **Backfill.** Process tenants in bounded retryable batches with a source ID and target ID mapping. Resolve role grants via linked users, then companies, branches, locations, employees, histories and dependent rows. Retain unknown values in a restricted exception queue. Do not silently grant access or invent verification dates.
4. **Protect.** Re-encrypt bank values with managed keys and verify round-trip privately. Retain last four digits only for ordinary display. Verify file ownership, checksum and private download authorization. Permit at most one effective primary verified account. Prevent overlaps using effective dates and transaction-safe constraints.
5. **Reconcile.** Compare legacy and expanded reads before switching each tenant. Require zero unexplained missing or duplicate records, zero cross-tenant links and matching published payroll totals by period. Reconcile leave from opening postings and reservations. Preserve original punches and issued PDFs. Run backfill twice and compare counts and totals.
6. **Cut over.** Keep writes compatible during transition. Switch by capability after sign-off, monitor failures, then enforce required fields and uniqueness on validated data. Index tenant plus company/code, employee plus effective date, status plus due date and audit subject/time where query patterns justify them. Protect referenced masters.
7. **Roll back.** Stop the affected writer, retain an event checkpoint and switch to compatible reads only after checking new-only changes. Reconcile or replay those changes with deduplication. Keep restricted data masked and permission checks active. Leave additive tables in place. Schedule legacy retirement separately after retention and recovery review.

## Engineering checklist for each phase

- [ ] Add tenant-owned models and migrations under [backend HRMS](../backend/modules/hrms/). Keep reads in selectors, writes in services and business views behind TenantScopedMixin. Validate tenant and company for every foreign key.
- [ ] Use record_audit for mutations with redacted metadata. Use publish for cross-module effects, stable event keys and idempotent consumers. Extend [PMG interfaces](../backend/modules/pmg/interfaces.py) for scope validation beyond project_exists when needed.
- [ ] Add service, API, isolation, permission, retry and migration tests with synthetic fixtures. Check concurrent submissions and revoked access.
- [ ] After API changes run make schema and include contracts/openapi/schema.yaml. Regenerate the API client through its generator. Keep generated sources untouched by hand.
- [ ] Extend [HRMS frontend](../frontend/features/hrms/src/) pages Access, Settings, Employees, MyProfile and Recruitment first. Add role-specific screens and loading, error and validation states. Keep feature dependencies within shared packages.
- [ ] Run make check and verify frontend pnpm typecheck. Review staging reconciliation and business acceptance evidence before rollout.

**Phase 1 starting scope (implemented).** Build a permission matrix for existing employee list, detail, profile, file download and bank endpoints. Write allow/deny tests for self, manager, HR, expired grants and other tenants. Introduce scoped grants with compatible reads, then add master configuration and employee sections.
