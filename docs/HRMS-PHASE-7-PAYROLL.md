# Phase 7 | Payroll and compensation

Local source implementation, 1 January 2027. Runtime, Finance review and rollout remain open.

## Owner verification

Use a separate test environment with synthetic employees and the project virtual environment.
Review migration 0031 before running it. It adds 11 tenant models and reuses the historical
payslip ID, tenant and timestamp fields in migration state. Existing published slips stay intact.
Confirm the tenant fields, constraints and managers on both SQLite and PostgreSQL.

From backend, run these checks first.

```bash
python3 manage.py check
python3 manage.py makemigrations hrms --check --dry-run
python3 manage.py migrate hrms --plan
pytest modules/hrms/tests/test_payroll*.py -q -rs
pytest modules/hrms/tests/ -q -rs
python3 manage.py spectacular --validate --fail-on-warn > /dev/null
```

Resolve drift, validation failures and unexpected skips before rollout. Confirm a tested
backup and restore procedure for the chosen database. The root make backup command targets
the native SQLite setup. Apply only on a staging copy at 0030 with no later migration.
Review existing payroll drafts, approvals and grants before deploying the new publish gate.

```bash
python3 manage.py migrate hrms 0031_payroll_management
python3 manage.py showmigrations hrms
python3 manage.py seed_navigation --tenant TENANT_UUID --payroll-only --dry-run
```

Review the preview, inherited permissions and any custom placements. Replace TENANT_UUID.
The scoped seed expects both parent menus. It retains the ctc menu code and existing IDs,
updates the CTC label to Employee Salary and leaves account activation separate.
Payroll Encashment handles settlement. Leave Encashment remains under Leave Management.

```bash
python3 manage.py seed_navigation --tenant TENANT_UUID --payroll-only
python3 manage.py seed_navigation --tenant TENANT_UUID --payroll-only --dry-run
cd ..
make schema
cd frontend
pnpm gen:api
pnpm exec tsc --noEmit --incremental false -p features/hrms/tsconfig.json
pnpm exec tsc --noEmit --incremental false -p apps/web/tsconfig.json
```

## Operating sequence

1. Review company and tenant access. Payroll generation and publication rights expose
   payroll data across the tenant. Selected roles need tenant scope, payslip add or
   approve and appropriate page grants. Use separate named makers and approvers.
   Bank export additionally requires access to unmasked employee bank records.
2. Configure rule versions effective on month starts. A separate approver accepts or
   rejects each version. Activate a payroll policy with the Finance rationale. Payroll
   calendar cutoff is an advisory date. Full-month attendance lock remains mandatory.
3. Assign a manual salary, choose an approved template or explicitly import a finalized
   offer for an active employee. CTC imports basic DA, HRA, medical, conveyance and flexi.
   Reconcile gross and configure deductions separately. Expected variable amounts and
   recruitment tax estimates do not trigger payroll payments. Salary revisions require
   a different reviewer from the author and employee. Existing salary records are retained.
4. Open months in order. Review attendance, approved overtime, weekly offs, holidays,
   paid leave, unpaid leave, half days and missing attendance. Complete the separate
   attendance lock. Resolve leave shortage manually with HR. Use no automatic EL recovery.
5. Submit inputs with stable references and independently approve them. Loans use fixed
   monthly installments capped by outstanding principal. Loan recovery posts on closing.
   Arrears are approved manual adjustments. Reimbursement is paid separately from gross.
   Eligible comp-off requires a positive approved daily rate, the oldest fully unused credit,
   an open leave period, no conflicting OT and independent HR approval. Usage posts at
   publication. Approved leave encashments must be selected explicitly.
6. Generate monthly drafts. A failed calculation blocks review. Verify the current run
   and exceptions before approval. Return or reopen unpublished runs with a reason.
   Recalculate after corrections. The approver must differ from the maker and reviewer.
   Publication rechecks inputs and emits the payslip event. Published slips are immutable.
7. Prepare a single payment batch with a unique reference using verified primary accounts.
   The payroll approver cannot prepare the batch. Protect the Excel register as sensitive
   data. It is a preparation file for manual reconciliation. No funds are transferred.
   Check the bank format, amount and status independently. Another authorized reviewer
   matches each amount and unique bank reference. Close only when totals reconcile.
8. Check employee-only published slip visibility and PDF download, manager restrictions,
   HR and Finance permissions, exports, stale sessions, repeated commands, multiple
   companies, concurrent approvals and tenant separation. Verify document conversion
   in the target environment. Resolve unmatched legacy drafts before closing.

## Calculation and limits

Monthly INR payroll uses calendar days. Salary segments are weighted by credited days.
Periods outside employment do not become LOP. A fixed monthly deduction is weighted by
the segment share of eligible days if that segment has paid time. Percent deductions
use prorated basic. Rounding uses two decimal places. Confirm D06 and D07 with HR and Finance.

Rules support fixed amounts, percentage of basic or gross, gross eligibility ranges,
caps, employee lists and employer contributions. An empty eligibility list covers all
employees in the company. Component names drive PF, ESI, professional tax and TDS filters.
Review rule overlaps, labels and duplicates before activation. There are no embedded
legal rates, automatic annual tax declarations, tax regime calculations or government filing.
Bank-specific layouts, automated disbursement, automatic retroactive arrears and historical
backfill are outside this implementation. Project reporting uses month-start assignments.
Annual reporting covers published slips in the selected calendar year.
Test real company rounding, bank format, exceptions and historical comparisons separately.

## API and navigation

The shared payroll command and query contract is exposed under /api/v1/hrms/ with these
resource paths. Menu permissions are checked on the server. Use op=read for a workspace
or GET with a month start and menu code. Mutations require company, operation, menu,
month and the current version where applicable. Existing salary and payslip routes remain.
Legacy generation is for unconfigured drafts only. Legacy publication requires one
company and one approved run. Use the company-specific screens for managed payroll.

- payroll-masters/
- payroll-policies/
- payroll-periods/
- payroll-salaries/
- payroll-revisions/
- payroll-inputs/
- payroll-loans/
- payroll-claims/
- payroll-statutory/
- payroll-runs/
- payroll-approvals/
- payroll-payments/
- payroll-reconciliation/
- payroll-reports/
- payslips/{id}/document/

| Parent | Screen | Route |
|---|---|---|
| Core Master Setup | Salary Component Master | /hrms/salary-component-master |
| Core Master Setup | Salary Structure Template | /hrms/salary-structure-template |
| Core Master Setup | Payroll Policy | /hrms/payroll-policy |
| Core Master Setup | Payroll Calendar | /hrms/payroll-calendar |
| Core Master Setup | Statutory Configuration | /hrms/statutory-configuration |
| Core Master Setup | Tax Configuration | /hrms/tax-configuration |
| Core Master Setup | Overtime Rate Master | /hrms/overtime-rate-master |
| Core Master Setup | Deduction Rules | /hrms/deduction-rules |
| Core Master Setup | Loan & Advance Type | /hrms/loan-advance-type |
| Core Master Setup | Reimbursement Category | /hrms/reimbursement-category |
| Core Master Setup | Bonus & Incentive Type | /hrms/bonus-incentive-type |
| Core Master Setup | Bank Payment Configuration | /hrms/bank-payment-configuration |
| Payroll & Compensation | Payroll Dashboard | /hrms/payroll-dashboard |
| Payroll & Compensation | Employee Salary | /hrms/employee-salary |
| Payroll & Compensation | Salary Revisions | /hrms/salary-revisions |
| Payroll & Compensation | Payroll Period | /hrms/payroll-period |
| Payroll & Compensation | Attendance Summary | /hrms/attendance-summary |
| Payroll & Compensation | Leave & LOP | /hrms/leave-lop |
| Payroll & Compensation | Overtime | /hrms/overtime |
| Payroll & Compensation | Variable Earnings | /hrms/variable-earnings |
| Payroll & Compensation | Bonus & Incentives | /hrms/bonus-incentives |
| Payroll & Compensation | Loans & Advances | /hrms/loans-advances |
| Payroll & Compensation | Reimbursement | /hrms/reimbursement |
| Payroll & Compensation | Other Deductions | /hrms/other-deductions |
| Payroll & Compensation | Payroll Encashment | /hrms/payroll-encashment |
| Payroll & Compensation | Arrears | /hrms/arrears |
| Payroll & Compensation | Monthly Salary | /hrms/payroll |
| Payroll & Compensation | Payroll Verification | /hrms/payroll-verification |
| Payroll & Compensation | Payroll Approval | /hrms/payroll-approval |
| Payroll & Compensation | Payslips | /hrms/payslips |
| Payroll & Compensation | Statutory Deductions | /hrms/statutory-deductions |
| Payroll & Compensation | Bank Payment | /hrms/bank-payment |
| Payroll & Compensation | Payment Reconciliation | /hrms/payment-reconciliation |
| Payroll & Compensation | Payroll Closing | /hrms/payroll-closing |
| Payroll & Compensation | Payroll Reports | /hrms/payroll-reports |
