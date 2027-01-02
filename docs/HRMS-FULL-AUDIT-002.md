# HRMS audit 002

## Current verification summary

FIX-001 through FIX-005 have source changes. The last reported 846 HRMS
passes cover FIX-001. Later Ruff checks do not establish runtime correctness.
The original priority register below records the pre-fix findings. Use the
[tracker](HRMS-IMPLEMENTATION-TRACKER.md) for current status and the
[checklist](TESTING-CHECKLIST.md) for payment, closure and dashboard acceptance.
UI-002B covers both Reports labels. Tenant menu grants still need verification.

2 January 2027 · ASMEP-HRMS-FULL-AUDIT-002 · Source review and owner test evidence

## FIX-005

Payments exports now use inclusive payment dates, including one-sided filters.
Historical results may change for cases opened outside the payment period.
Verify matched and voided rows in Excel and PDF across month boundaries.

Under Reports, Attendance and Payroll open their report pages. Attrition opens
Exit Reports, where the user selects Attrition. Monthly Salary keeps its route.
Verify tenant menu labels and role access in the browser. Headcount, Management
Reports and Geo-fencing have no confirmed dedicated destination in this review.

## FIX-003 and FIX-004

An independent approver can reject a pending settlement payment with a reason.
The voided entry retains its reference and history but releases its amount.
This does not reverse a transfer. Verify partial payments, stale snapshots,
concurrent matching and payroll reference conflicts before rollout.

Pending withdrawals now hold access closure. New requests still stop after
the last working day. HR can decide outstanding requests after that date.
Approval cancels closure. After rejection, process the due closure again.
Monitor blocked closures daily because access can remain active during review.
Confirm scheduler authority, direct report reassignment and company date boundaries.

Ruff checks passed. Owner runtime, browser and Finance verification remain open.

## FIX-002

2 January 2027. P1.3 source and static checks are complete. Owner runtime and
Finance verification remain open. No migration, UI or API contract change.

- Monthly payroll and final salary share services/salary_calculation.py.
  Use the final month rates and employee eligibility through the last working day.
  Apply approved overtime and configured rules. Reimbursement remains outside
  the deduction basis. Employer contributions stay outside employee net pay.
- A published final slip still requires FIX-001 reconciliation. Without a slip,
  include approved final-month inputs only, block other unresolved periods and
  reserve the employee and inputs from payroll. Existing unpaid leave claims
  linked to inputs count once. Only explicitly selected comp-off credits qualify.
  Validate them again and post usage at final closure. The isolated comp-off
  test substitutes the leave period lookup. Verify actual period and ledger behavior.
- Replace the monthly EMI with remaining principal after posted installments.
  Negative balances use the exit recovery workflow. Monthly payroll still rejects
  negative pay. Validate notice, gratuity and manually entered amounts separately.
- Review or revise earlier unpaid drafts before approval. Where a payment has
  started against a legacy snapshot, compare aggregate salary and deductions
  separately. Changed totals or new inputs block continuation. Correction of
  unmatched payments remains P1.4. Test partial payments across policy changes.
- Before rollout, compare a monthly run with an equivalent mid-month exit and
  verify payroll publication after reservation. Test duplicate references, rate
  changes, overtime overlap and concurrent approval on PostgreSQL.

## FIX-001

2 January 2027. P1.1 and P1.2 have source fixes and regression tests.
The owner reported 196 focused passes and 846 full HRMS passes, four skips
and 110 warnings. The findings below preserve the original audit.

- The shared calculation checks published slips against closed periods by company,
  year and month. Only zero-net slips skip bank matching. Draft slips still block.
  Historical published slips without a closed period now require reconciliation.
- Pending and reviewed claims block calculation and subsequent approval and
  payment checks. Approved claims linked to closed payroll remain excluded.
  New confirmed claims and late approvals are blocked after a payment entry,
  partial settlement or closure. Rejection can still release reservations.
- Ruff lint and formatting passed. Verify the focused and full suites before
  accepting these fixes. P1.3 through P1.5 remain open.

## Decision

Start with Payroll, Leave and Exit reconciliation. Keep unattended account closure
and production settlement acceptance pending until the scenarios below are signed off.
No confirmed P0 incident was established. P1 findings describe reachable code paths
or unresolved controls. No live employee data or actual incorrect payment was observed.

## Evidence and limits

- The owner reported 140 Exit passes and 842 full HRMS passes including Exit,
  four skips and 110 JWT key warnings. Two tests need PostgreSQL row locks and
  two require Poppler. The warnings describe a nine-byte test signing key.
  Production settings were outside this review.
- The owner reported clean Django and migration checks, migration 0034 applied,
  both navigation groups seeded, a clean repeat preview, strict schema generation,
  client generation and both TypeScript checks. This supersedes earlier pending notes.
- The review compared the navigation manifest, seed, RBAC, frontend destinations,
  HRMS routes and shared controls, API registrations, service and model sources,
  test names, schema paths and project records. Counts describe source coverage.
  They cannot establish browser behavior, actual grants or calculated amounts.
- Inventory included 34 numbered migrations and 94 test files. The schema contains
  249 HRMS path entries. All 91 single-segment literal path registrations checked
  had schema entries. All 139 page wrappers declaring a literal resource had a
  matching path after accounting for the payroll prefix in hooks/usePayroll.ts.
  Repeated resources share endpoints. Payload and response equivalence remains untested.
- No agent runtime tests, database operations, Git, browser, external services,
  schema regeneration or application edits. No legal or statutory validation.

## Priority register

Paths below are relative to backend/modules/hrms unless qualified.

### P1.1 · Zero-net payslip blocks settlement

services/payroll_payment.py lines 17 and 55-62 create and count payments only for
positive net pay. services/exit_calculation.py lines 83-92 require a matched payment
for every published payslip, including earlier months. A closed zero-net slip has
no payment to match. This can block the employee indefinitely.

Require payment matching for positive liabilities. Verify closure for zero-net
periods without a fabricated transaction. Test prior and final zero-net months,
unclosed periods, positive unmatched slips and matched positive slips.

### P1.2 · Reviewed leave cash can be omitted

services/leave_encashment.py lines 55-69 retain a reservation in reviewed status
until HR decides. services/exit_calculation.py lines 120-123 block pending claims
and include approved claims. Reviewed claims fall between the two checks.
An exit can close before HR resolves the amount.

Block unresolved reviewed claims. Test pending, reviewed, rejected, approved,
already paid through payroll and already settled claims. Recheck before payment
and prevent late approvals from leaving an unpayable balance.

### P1.3 · Final salary and monthly payroll can diverge

services/exit_calculation.py lines 29-43 and 95-103 use payroll_service.compute
when there is no final slip. services/payroll_calculation.py lines 28-104 layer
overtime decisions, comp-off overlap, approved inputs and configured deductions
on top of that calculation. Exit stores overtime minutes but does not price them
or stop unresolved overtime. services/payroll_period.py lines 25-31 exclude
reserved employees from the monthly run. A monthly run cannot be assumed to
supply the difference later.

Confirm which amounts Finance handles manually. Block unresolved overtime and
require a line-by-line reconciliation before approval. Compare two equivalent
mid-month departures through payroll and settlement. Include rate changes,
comp-off, deductions, zero pay, paid leave, loans and an existing matched slip.
Preserve single ownership of every amount.

### P1.4 · Incorrect pending payment has no correction workflow

services/exit_master.py lines 328-330 expose record, match and download.
services/exit_settlement.py lines 41 and 131-181 count pending entries against
the remaining amount and block revision once a payment exists. A wrong full
amount reference can prevent a replacement. A stale input can also stop matching.

Design an independently authorized void for unmatched entries with reason and
history. Preserve matched records. Test incorrect references, partial payment,
duplicate clicks, stale snapshots and simultaneous match versus void.
Payroll checks its own payment references at services/payroll_payment.py line 46.
Exit checks both stores at services/exit_settlement.py lines 146-147. Confirm
whether references must be unique in both directions.

### P1.5 · Departure cutoff needs an operational decision

services/exit_access.py lines 19-28 allow processing while withdrawal is awaiting
a decision. Pending adjustments expire. services/exit_separation.py lines 185-206
limit withdrawal decisions to the last day. services/employee_service.py lines
253-259 block offboarding while direct reports remain. Approval schedules a row.
The owner must arrange execution and monitoring of process_exit_closures.
The review did not inspect external scheduler configuration.

Confirm the policy for unresolved withdrawals before enabling unattended processing.
Test approved withdrawal, unresolved withdrawal, reassigned reports, revoked
scheduler authority, company midnight, repeat execution and access after closure.
Escalate blocked closures to HR on the due date.

## Module and integration review

| Area | Evidence | Remaining work |
|---|---|---|
| Core masters | 55 navigation entries. 15 catalogue definitions resolve by code before label fallback. | P2. Verify tenant codes. Missing codes can send Departments, Designations and Branches to shared Settings. |
| Employee | Employee master, import, activation, reporting-line checks and offboarding services exist. | P2. Test imports, future DOB, report reassignment and legacy offboarding. Even a draft separation type triggers the legacy guard in services/employee_service.py lines 238-244. |
| Recruitment and onboarding | Five joining routes are built from joiningMenus. Activation creates a login and employee role in services/employee_activation.py lines 48-67. | P2. Verify the accepted offer through first salary. Activation has no direct salary creation step. Confirm the separate salary approval handoff. |
| Attendance | 18 entries. Shifts opens its dedicated manager in Settings.tsx. Mobile Punch calls the web punch endpoint in MyAttendance.tsx line 22. | P2. Geo-fencing has no dedicated destination and the web punch accepts no coordinates. Decide whether to hide the entry. Keep shift expansion deferred. |
| Leave | Approval history, reservation, cancellation and attendance reversal exist in services/leave_service.py and leave_approval.py. | P1.2 first. Verify locked periods and half-day reversal. EL shortage conversion remains manual by design. |
| Payroll | 23 entries. Approval, payment matching and period close exist. Comp-off requires explicit selection. | P1.1, P1.3 and P1.4. Compare paid claims, deductions and outstanding loans before release. |
| Policy and compliance | 22 entries. Assignment, recurring calendar and confidential cases have separate services. | P2. Test new hires, committee removal, evidence access, retention and reminder delivery. A reminder record alone cannot confirm delivery. |
| Engagement | 22 entries. Expense approval checks active budget exposure. Anonymous surveys restrict text and enforce a reporting threshold. | P2. Validate workbook totals, competing approvals, participation privacy and exports. |
| Exit | 33 operational entries and nine masters. Workflows include closure, documents, payments and reports. | P1.1 through P1.5. Test rendered documents and delivery after account closure. |
| Permissions | Selected assignments, personal menus and company management checks exist in access.py and kernel/rbac/policy.py. | P2. Compare sidebar, route and API behavior under employee, manager, HR, Finance and revoked roles. Payroll view also requires generate or publish rights. |
| UI and dates | Shared DateControl.tsx uses DD-MM-YYYY and checks supplied bounds. | P3. Verify DOB and historical fields in browser, future planning dates, mobile layout, empty states and downloaded dates. |
| Database and API | The owner confirmed migration 0034 and generated contracts. | P2. Run PostgreSQL concurrency checks and validate representative command payloads and errors. |
| Testing and release | Owner suite passed with the exceptions above. | P2. Restore skipped coverage, review test-key warnings and collect browser and business sign-off. |
| Deferred work | Performance has five manifest entries. | P4. Keep Performance and additional shift features on hold. |

## Navigation and reporting

The HRMS manifest has 216 child labels across 11 groups, with no exact duplicate
child labels. This does not establish the state of the seeded tenant.
In frontend/apps/web/src/config/routes.ts lines 202-203 and 227-236, Monthly
Salary and the Reports group Payroll entry share /hrms/payroll. Headcount,
Attendance, Attrition and Management Reports lack explicit destinations and
can fall back to the root. Along with Geo-fencing and the five deferred Performance
items, ten labels lack a dedicated mapping after catalogue resolution.
Confirm each intended destination before adding or consolidating screens.

P2. selectors/exit_reports.py lines 44-87 and 129-144 filter payments through
case creation dates. A case opened in January and paid in February can be absent
from a February payments export. Clarify whether the filter means case date or
payment date. Verify date boundaries and company time zones.

## Delivery sequence

1. ASMEP-HRMS-FIX-001 covers P1.1 and P1.2 with focused regression tests.
2. Reconcile final pay and provide safe payment correction under P1.3 and P1.4.
3. Confirm cutoff ownership and exercise P1.5 before scheduling.
4. Resolve menu and report mapping, then validate roles, dates and browser workflows.
5. Repeat the complete suite and contract checks. Keep one grouped backend command
   and one grouped frontend command for the owner. Record results separately.
