# Dashboard integration

At / the web shell selects a dashboard by authorized current module. HRMS
opens the employee dashboard and Global opens Access Control Center. Other
modules retain the calendar. See [UI decisions](UI-IMPLEMENTATION-TRACKER.md).

## HRMS

[HrmsDashboard](../frontend/apps/web/src/components/HrmsDashboard.tsx)
uses [dashboard hooks](../frontend/apps/web/src/hooks/useDashboard.ts).
Paths below are relative to /api/v1/hrms/.

| Feature | Source | Behavior |
|---|---|---|
| Company attendance | GET attendance-management/ | HR or administrator with dashboard access. Filter by company and month. |
| Personal attendance | GET attendance/calendar/ | Own records and company-local punches. |
| Punch | POST attendance/punch/ | Refresh personal history, confirm the next punch and submit once. |
| Leave and holidays | GET leave-management/ | Selected company and year. Extend the range over year end. |
| Corrections | GET attendance-regularizations/ | Pending pages matched to the visible leave roster. |
| Decisions | POST leave-requests/{id}/{decision}/ or attendance-regularizations/{id}/{decision}/ | Prompt for a note and send approve or reject. |
| Celebrations | POST engagement-celebrations/ | Company read operation subject to privacy preferences. |
| Payroll cutoff | POST payroll-periods/ | Read payroll dashboard for current and adjacent month when required. |

The weekly chart rounds present records divided by scheduled register records
to a percentage. Exclude holidays and weekly days off. Today includes an open
incomplete check-in. No live biometric status has been verified.

Pending totals exclude own requests and returned leave. Visible requests can
still fail server stage, prior approver or period checks. Confirm correction-only
roles because roster visibility can differ. A concurrent device punch can change
the next punch direction. Interviews remain links pending date field verification.

## Global

[GlobalDashboard](../frontend/apps/web/src/components/GlobalDashboard.tsx)
uses /api/access/ resources. Require management access, active assignment
and authorized submenu actions. Check matrix and action permissions together.

| Display | Source and interpretation |
|---|---|
| Users | Directory count from users. Separate from sessions. |
| Roles | Active roles. Count each user once per role across qualifying user-roles. |
| Expiring | Active unrevoked assignments starting at or before now, ending after now and within 168 hours. Count assignments individually. |
| Access at a glance | Active view rules from role-permissions by role and module. Does not establish effective scope. |
| Modules and menus | Configured modules, menus and permission records. No inferred unmapped total. |
| Recent activity | First four audit records with readable action, actor when available, time and entity type. |

Dates are re-evaluated each minute using the browser clock. Missing counts may
show zero with availability text. Failed login zero is a placeholder. MFA and
lockout totals remain unavailable. Review large list aggregation before rollout.

See [Global management](GLOBAL-MANAGEMENT.md) and [acceptance checks](TESTING-CHECKLIST.md).
