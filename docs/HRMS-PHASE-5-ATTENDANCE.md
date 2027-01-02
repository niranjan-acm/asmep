# HRMS Phase 5 | Attendance Management

31 December 2026 · ASMEP-ATT-UI-001 · Sidebar integration, owner seeding and browser verification pending

## Entry points and access

- Open Attendance & Shift Management in HRMS. My Attendance shows the personal calendar.
  Mobile Punch records attendance and Regularization accepts corrections. These require an employee profile.
  Record IN, OUT, IN, OUT in order. The web punch button rejects repeats within 15 seconds.
- Managers use /hrms/team-attendance for recorded days, status and late filters.
  Review attendance corrections at /hrms/regularization-approval. Combined approvals remain available.
- HR and administrators open Attendance Dashboard directly without a linked employee profile.
  Choose a company and month. The register includes employment dates without records.
  Filters apply to screen results. Excel exports the entire selected company month.
- Active RBAC assignments require tenant scope and view on attendance-shift-management.
  Import requires add, manual corrections require edit and policies, period transitions
  and overtime decisions require approve. Verify role grants before rollout. The existing
  parent menu code stays in place for compatibility. No shift setup is required.
- Biometric Devices manages tenant terminals. A device without a location covers the tenant.
  A location-bound device can submit for that location only. Store a new device key privately.
  New keys include a tenant prefix. For old keys send X-Device-Tenant with the tenant UUID
  alongside X-Device-Key. Update bridges before rollout and verify both credential formats.

## Sidebar rollout

From backend with the virtual environment active, the owner previews the existing tenant.
Replace TENANT_UUID with the tenant identifier. Review additions and ordering before applying.

```bash
python3 manage.py seed_navigation --tenant TENANT_UUID --attendance-only --dry-run
python3 manage.py seed_navigation --tenant TENANT_UUID --attendance-only
```

This option requires the existing parent, preserves custom placements and grants,
and does not activate accounts. Review role grants for the new children. Sign in again.
Verify the selected label after direct opening, refreshing and switching roles.
Shifts and Geo-fencing retain their existing behavior.

| Menu | Route |
|---|---|
| Attendance Dashboard | /hrms/attendance-management |
| My Attendance | /hrms/attendance |
| Mobile Punch | /hrms/mobile-punch |
| Team Attendance | /hrms/team-attendance |
| Attendance Register | /hrms/attendance-register |
| Manual Attendance | /hrms/manual-attendance |
| Attendance Policy | /hrms/attendance-policy |
| Regularization | /hrms/regularization |
| Regularization Approval | /hrms/regularization-approval |
| Late Coming | /hrms/late-coming |
| Missing Punch | /hrms/missing-punch |
| Overtime Management | /hrms/overtime-management |
| Biometric Devices | /hrms/biometric-devices |
| Attendance Import | /hrms/attendance-import |
| Monthly Finalization | /hrms/monthly-finalization |
| Attendance Reports | /hrms/attendance-reports |

The dashboard, register and reports share the company register. Department filtering
uses the current employee directory when permitted. Company exports cover the full month.
Non-HR reports show only recorded days returned by the scoped attendance API.
Overtime decisions are on Overtime Management. Menu visibility does not replace API authorization.

## Calculation and corrections

Use company local dates. Schedule future policies for a company or location. The most recent
effective location policy overrides the company policy. Suggested form values are 09:30
to 18:30, 480 and 240 working minutes, 15 minutes of grace and seven correction days.
HR must review these values. No policy is installed automatically. Without a policy,
existing shift settings still apply when present. Otherwise the fallback is 480 and 240
minutes with no late flag. No roster or overnight pairing is included.

Each completed pair contributes working time. Gaps between pairs are breaks. An odd count
leaves the day incomplete. Raw stamps have no direction field, so check missed intermediate
punches manually. Replays with the same employee and timestamp are ignored. Review historical
multi-punch days before importing late records. No historical backfill runs automatically.

The register labels elapsed unrecorded working days absent, future or current days open,
and calendar exceptions holiday or weekly off. Derived labels do not create payroll records.
Manual Office, OD or WFH entries and approved corrections use one continuous interval.
They preserve the punch log and take priority over subsequent punch calculations.
Full-day leave blocks manual changes. Cancelling leave rebuilds attendance from punches
and removes the derived leave-only row when there is no punch. Audit history is retained.

Overtime is the time above the policy full-day threshold on a completed day. HR can approve
or reject it. Recalculation resets the decision. No new payroll payments or automatic
deduction rules are introduced. Reconcile against existing payroll calculations.

## Workbook and API

Use an XLSX active sheet with employee_code as text and timestamp as an Excel datetime
or ISO datetime. Naive times use company time. Use explicit offsets around clock changes.
The limit is 5,000 punches, 2 MB compressed and 12 MB expanded. The file defines the dates,
independently of the displayed month. A failed transaction rolls back the batch.

| Endpoint under /api/v1/hrms/ | Usage |
|---|---|
| attendance/calendar/ | GET personal calendar and raw punches with month as YYYY-MM-01 |
| attendance-management/ | GET month and optional company UUID. Set export=true for XLSX |
| attendance-management/ | POST company and op with operation fields below |

| op | Fields |
|---|---|
| policy | effective, location or null, start, end, full, half, grace, window |
| manual | employee, day, start, end, reason, mode |
| overtime | employee, day, minutes, approve |
| period | month, locked, reason, reconciled |
| import | upload via multipart |

## Owner verification before rollout

1. Back up the target and review the HRMS migration graph through 0029. Check model
   drift and migration plans. Apply only after owner review. Preserve the existing key.
2. Run attendance, leave, payroll and access tests on an isolated test database.
   Verify concurrent ingestion, retries, two-tenant isolation, wrong roles, inactive
   devices, scope changes, location precedence and historical data on the target engine.
3. Validate and regenerate OpenAPI with make schema, then regenerate the client with
   pnpm gen:api in frontend. Review the existing recruitment schema gap too.
4. Check the employee, manager and HR pages with synthetic records. Verify browser and
   company timezone differences, break pairs, missing stamps, corrections, holidays,
   import rollback, export totals, device integration and denied self-approval.
5. Only close a completed month after reconciling leave, unresolved absences and working
   hours. Pending leave or corrections, incomplete punches and undecided overtime block
   closure. Published payroll blocks reopening. Reopening requires a reason.
   Reconciliation is an HR attestation pending the Phase 6 ledger. Defer production
   closing until Phase 6 reconciliation is validated.
6. Confirm large register performance and cutoff rules. Shift management remains an
   optional add-on. Leave Management follows attendance verification.
