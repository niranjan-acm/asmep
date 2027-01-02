# Phase 11 · Exit and Full and Final Settlement

2 January 2027 · ASMEP-EXIT-FULL-IMPLEMENT · Local source and static checks complete

## Owner verification

1. Use an isolated test environment. Check Django, migration drift and the plan for
   hrms.0034_exit_management. Run the exit tests and the full HRMS suite.
2. Generate and validate the OpenAPI schema with warnings treated as errors.
   Preview seed_navigation with the intended tenant, --exit-only and --dry-run.
3. Review the backup, migration, existing direct grants and both navigation groups.
   Apply through the owner environment. Check showmigrations and repeat the scoped
   preview after the seed. Verify the five existing menu IDs and permissions.
4. Generate the API client. Typecheck HRMS and web. Verify both roles and browser
   behavior with realistic volumes. Tables search and paginate the scoped response locally.
5. Confirm D08 rules, amounts and signatories with HR and Finance before rollout.
   The implementation makes no statutory determination. Performance remains deferred.

## Navigation and setup

Use the existing HRMS module. The scoped seed does not provision users or schedule jobs.
Approve each master with another authorized account. Revisions create new versions.
The latest approved effective version of a code controls new selections. After a
type revision, review reason links to that version.

| Group | Screens |
|---|---|
| Core Master Setup | Separation Type Master, Separation Reason Master, Notice Period Policy, Exit Checklist Master, Clearance Department Master, Exit Interview Questionnaire, F&F Settlement Policy, Gratuity Configuration, Exit Document Template |
| Cases | Exit Dashboard, Resignation, Resignation Approval, Resignation Withdrawal, Notice Period, Notice Period Waiver, Termination, Retirement, Absconding, Contract Expiry |
| Handover and clearance | Exit Checklist, Handover, Knowledge Transfer, Project Handover, Clearance, IT & Asset Clearance, Finance Clearance, Exit Interview, No Dues Certificate |
| Settlement | Final Settlement, Pending Salary, Exit Leave Encashment, Gratuity Calculation, Notice Pay Recovery, Loan & Advance Recovery, Settlement Approval, Settlement Payment |
| Documents and closure | Relieving Letter, Experience Certificate, Settlement Statement, Employee Account Closure, Exit History, Exit Reports |

## Workflow and decisions to confirm

- Link the employee account before personal actions. Employees draft and submit
  resignations. HR initiates other separations. The type controls required PDF
  evidence, notice, interview and management approval. A manager can recommend
  release or retention. HR can return a resignation or reject the case.
- Employee notice days override the chosen policy when present. Count calendar
  days inclusively or from the following day. Confirm the final day separately.
  Notice is tracked on the case. The employee profile changes at effective departure.
- Approval generates checklist and clearance records from active masters. Assign
  owners and complete mandatory tasks. Record equipment debts for independent
  approval. Project handover checks IDs through PMG and records recipient acceptance.
  Actual PMG ownership changes remain external to this workflow.
- Review withdrawals and notice adjustments before the cutoff. A granted withdrawal
  cancels scheduled actions. FIX-004 supersedes the former automatic withdrawal
  expiry rule. An outstanding withdrawal blocks closure and leaves access active.
  New withdrawals stop after the last day. HR can decide an existing request
  later. After rejection, retry due closure for a case restored to notice.
  Pending notice adjustments expire during successful closure.
  An approved date change reschedules closure and open clearance tasks.
- Closure becomes due the day after the last working day in company time.
  Reassign direct reports first. Use Employee Account Closure or the owner-operated
  process_exit_closures command with --tenant. Preview is the default. The --apply
  option executes due closures and requires the scheduling actor to retain authority.
  No scheduler was installed. Monitor failures and verify former sessions are denied.
  Closing access does not depend on settlement payment.
- Review the legacy offboard API for companies without any separation type or case.
  The employee screen routes users to managed exits. Test legacy compatibility before rollout.

## Settlement

- Require effective departure and completed mandatory clearance. Resolve missing
  attendance, corrections, leave, payroll inputs, loans and published payments.
  A paid final-month slip requires closed payroll. Without a slip the draft
  reserves final salary using the existing payroll calculation through departure.
  FIX-002 shares the salary calculation and reserves approved final-month inputs.
  Confirm selected comp-off posting at closure. Count outstanding principal once.
  Verify overtime, comp-off, tax, arrears and other variable amounts independently.
  Reconcile them through payroll or separately approved inputs once.
- Include approved leave encashment outside payroll and loan principal less posted
  installments. Notice recovery uses the selected salary basis times unwaived
  shortfall days divided by the policy divisor. Optional gratuity uses final basic
  pay times completed 365-day units times factor divided by divisor, subject to
  minimum service days and optional ceiling. These are provisional business rules.
- Compare components with the source records. Review, verify and approve in order.
  The preparer cannot approve. Consecutive reviewers must differ. A changed
  snapshot requires revision before payment. Check stale or disputed entries
  with Finance before recording funds. Non-voided payments block revision.
  FIX-003 lets a different authorized approver reject a pending entry with
  a reason even when its snapshot is stale. Retain its reference and history.
  The void releases the reserved amount. It does not reverse a bank transaction.
  Use a new reference for replacement. Matched entries cannot be voided.
  FIX-005 uses inclusive paid dates for Payments exports. Check the status
  column before reconciling totals. See the [audit](HRMS-FULL-AUDIT-002.md).
- Record external payments or recoveries with unique references. Positive payments
  require verified bank details or beneficiary evidence for a death case.
  A different operator matches each payment. Partial amounts stay open. A zero
  balance closes on approval. No money transfer or external accounting posting occurs.
- Configure templates with {employee}, {company}, {joining}, {last} and {reference}.
  The No Dues screen also handles acknowledgements, acceptances, waivers and
  separation letters. Check PDF rendering and controlled delivery after login closure.

## Acceptance checks

- Test employee, reporting manager, recipient, HR, Finance and administrator
  accounts with selected grants, revoked grants and separate companies and tenants.
  Verify encrypted evidence, interview visibility, PDF retrieval and all 20 report
  exports. General reports must exclude interview answers.
- Exercise simultaneous decisions, withdrawal versus closure and payroll versus
  settlement on PostgreSQL. Review proration, late attendance, paid claims, loan
  installments, negative balances, duplicate references and prior payments.
- Test DD-MM-YYYY display, future-date restrictions, responsive screens and download
  behavior. Confirm retention and signing requirements with the owner.
- Local checks passed for Ruff lint, Ruff formatting, HRMS and web TypeScript.
  Database tests, deployment, schema refresh, PDF rendering and browser acceptance
  remain with the owner. The earlier 702 HRMS passes cover Phase 10.
