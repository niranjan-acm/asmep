# Phase 6 | Leave Management

31 December 2026 · ASMEP-LVE-FULL-IMPLEMENT · Local implementation, owner acceptance pending

## Owner rollout

Keep a verified backup and recovery key. Existing balances are retained. Do not test on live
employee records. Review the new 0030 migration before applying it. It depends on HRMS 0029.
Use a separate isolated test database for pytest. Review each command before proceeding.

From the checkout root, first confirm the existing backup workflow fits the target database.
The repository's full backup command targets the native SQLite installation.

```bash
make backup
cd backend
source .venv/bin/activate
python3 manage.py check
python3 manage.py makemigrations hrms --check --dry-run
python3 manage.py migrate hrms --plan
pytest modules/hrms/tests/test_leave*.py -v -rs
pytest modules/hrms/tests/test_attendance*.py modules/hrms/tests/test_payroll_recruitment.py -q -rs
pytest modules/hrms/tests/ -q -rs
python3 manage.py spectacular --validate --fail-on-warn > /dev/null
```

After reviewing results and the recovery procedure, apply on a staging copy first.
Replace TENANT_UUID with the intended tenant. The menu command preserves custom placements
and existing grants. Review the preview before applying. Do not combine with account activation.

```bash
python3 manage.py migrate hrms 0030_leave_management
python3 manage.py showmigrations hrms
python3 manage.py seed_navigation --tenant TENANT_UUID --leave-only --dry-run
python3 manage.py seed_navigation --tenant TENANT_UUID --leave-only
cd ..
make schema
cd frontend
pnpm gen:api
pnpm exec tsc --noEmit --incremental false -p features/hrms/tsconfig.json
pnpm exec tsc --noEmit --incremental false -p apps/web/tsconfig.json
```

## Navigation

Sign in again after seeding. Check each role and direct URL. The employee pages require a linked
employee. HR administrators can open the dashboard and company tools without an employee profile.
Applications and Approvals retain the existing menu codes. The shared approvals route remains available.

The leave-only seed covers three Core Master Setup entries and 18 Leave Management entries.
Check the preview for changed inherited actions before applying. Direct grants stay on the
existing menu IDs. Review any skipped custom placements separately.

| Core Master Setup child | Route |
|---|---|
| Leave Type Master | /hrms/leave-type-master |
| Leave Policy | /hrms/leave-policy |
| Holiday Calendar | /hrms/holiday-calendar |

| Leave Management child | Route |
|---|---|
| Leave Dashboard | /hrms/leave-dashboard |
| My Leave | /hrms/leave |
| Applications | /hrms/leave-application |
| Leave Balance | /hrms/leave-balance |
| Leave History | /hrms/leave-history |
| Leave Calendar | /hrms/leave-calendar |
| Team Leave | /hrms/team-leave |
| Approvals | /hrms/leave-approvals |
| Leave Cancellation | /hrms/leave-cancellation |
| Leave Allocation | /hrms/leave-allocation |
| Leave Adjustment | /hrms/leave-adjustment |
| Leave Ledger | /hrms/leave-ledger |
| Compensatory Off | /hrms/compensatory-off |
| Leave Encashment | /hrms/leave-encashment |
| EL Deductions | /hrms/el-deductions |
| LOP | /hrms/lop |
| Leave Year Closing | /hrms/leave-year-closing |
| Leave Reports | /hrms/leave-reports |

Review Applications view, add and edit permissions, Approvals view and approve, and Leave Balance
view. Administrative commands require HR or administrator access and the appropriate tenant grant.
Verify that each manager can see only the intended team. Test wrong-tenant IDs, restricted evidence
downloads and self-approval denial. Review inherited parent and module grants before rollout.

## Operating sequence

1. Review active leave types and company holidays. Create an explicit period before activating policy.
   Calendar, financial and custom periods use the opening year as the existing balance key.
   Only one period can start per company and year. Periods cannot overlap or exceed 366 days.
   Reconcile old calendar-year balances and previous carry before switching to a financial year.
   Creating a policy does not rewrite existing balances or recreate historical transactions.
2. Select eligibility by company, branch, grade, department and employment category.
   The latest effective matching version wins. Configure thresholds, notice, backdating,
   probation, day parts, intervening off days, negative limits, evidence and approval stages.
   A request spanning a policy change must be split. No shift assignment is required.
   Retain the legacy quota rules until HR confirms replacement policies.
3. Annual pro-rating uses inclusive calendar days rounded down to a half day. Monthly credits
   use cumulative rounding across twelve months. HR runs Leave Allocation for each applicable
   month. Repeating the same monthly credit does not add it twice. No background schedule was
   installed. Existing opening balances are preserved. Review any prior full-year grants before
   using monthly credit. Manual types start at zero under a policy.
4. Excel imports add credits. Use the active sheet and the exact headers below. Maximum 1,000
   records and 2 MB. Use text employee codes, positive half-day units, a stable unique reference
   per balance and a reason. A duplicate reference rejects the batch. Check the ledger before retrying.

```text
employee_code | leave_code | days | reference | reason
```

5. Applications supports calculation preview, full or AM/PM days, handover, contact and an
   encrypted PDF up to 5 MB. Retain HRMS_PRIVATE_KEY. Verify evidence handling with synthetic
   documents. There is no malware scanner in this workflow. Returning for clarification retains
   the reservation. Correct the reason and resubmit, or withdraw and reapply to change dates.
   Different reviewers are required for successive stages. Generic approval uses the existing
   authorized scope. Explicit manager and head stages require the corresponding assignment.
6. Approval converts a reservation into usage. Rejection or withdrawal releases it. Cancellation
   reverses usage and restores punch-derived attendance. A derived leave-only attendance row
   with no punches is removed on cancellation. History and impact entries remain.
   Closed attendance dates block changes. Use an authorized open-period adjustment after review.
   EL deductions are explicit negative adjustments. Review unpaid leave and half days against
   payroll before publishing. No automatic EL shortage conversion is enabled.
7. Configure comp-off as a dedicated manual type with zero annual quota, no carry or cash,
   and a minimum number of worked minutes. Check a completed holiday or weekly off, attendance,
   duplicate claims and overtime exclusion. HR processes expiry separately. Review stale claims
   before closing. Encashment uses an HR-configured daily rate, retention and balance limits.
   Final approval emits hrms.encashment.approved.v1 for downstream handling. Finance settlement
   and automated disbursement are outside this implementation.
8. Review balance, ledger, leave and attendance reports. The request range filters requests.
   Balances and benefit reports use the opening year. Historical requests without a day breakdown
   use the starting date in grouped totals. Test Excel and PDF output with synthetic records.
   PDF generation uses the existing LibreOffice converter and needs deployment verification.
9. Create the next contiguous period. Review pending requests, adjustments, expiring credits,
   negative balances, prior carry and payroll. Preview company-wide carry and lapse before HR
   confirmation. Closing locks the period. Verify duplicate processing and rollback on staging.
   Verify concurrent writes on PostgreSQL before enabling real transactions.

## Verification limits

The agent ran Ruff and both TypeScript checks and compared the 21 route mappings.
Ruff excludes migrations. Django checks, migration execution, runtime tests, menu seeding,
browser acceptance, report rendering and contract generation remain owner steps.
There is no automatic reconciliation of historical data. HR must confirm D06 decisions.
Attendance UI corrections remain deferred. Payroll is the next planned phase after acceptance.
