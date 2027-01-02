# Employee Engagement

Phase 10 · 2 January 2027 · Local implementation, owner acceptance pending

## Owner verification

Use Bash and the project environment. Replace the tenant placeholder with the
confirmed target. Review the backup and use isolated test settings for pytest.
The backend command stops for confirmation after the preview. Proceed only if
0033 is the expected forward migration, with no rollback or unrelated changes.
The command generates the schema before the confirmation prompt. The navigation
preview uses existing kernel tables. Verify both groups and expect no changes
on the final preview. Commands stop on errors. Earlier successful operations
remain in place.

```bash
TENANT_UUID='REPLACE_WITH_TENANT_UUID' && cd /var/www/html/asmep/backend && source .venv/bin/activate && python3 manage.py check && python3 manage.py makemigrations hrms --check --dry-run && python3 manage.py migrate hrms --plan && pytest modules/hrms/tests/test_engagement*.py -q -rs && pytest modules/hrms/tests/ -q -rs && python3 manage.py spectacular --validate --fail-on-warn --file ../contracts/openapi/schema.yaml && python3 manage.py seed_navigation --tenant "$TENANT_UUID" --engagement-only --dry-run && read -r -p "Backup confirmed, 0033 and menu preview accepted? Type APPLY: " decision && [ "$decision" = APPLY ] && python3 manage.py migrate hrms 0033_employee_engagement && python3 manage.py showmigrations hrms && python3 manage.py seed_navigation --tenant "$TENANT_UUID" --engagement-only && python3 manage.py seed_navigation --tenant "$TENANT_UUID" --engagement-only --dry-run && echo "BACKEND VERIFICATION COMPLETED"
```

After backend success, refresh the client and check both projects.

```bash
cd /var/www/html/asmep/frontend && pnpm gen:api && pnpm exec tsc --noEmit --incremental false -p features/hrms/tsconfig.json && pnpm exec tsc --noEmit --incremental false -p apps/web/tsconfig.json && echo "FRONTEND VERIFICATION COMPLETED"
```

## Navigation and API

The first five rows belong to Core Master Setup. The others belong to Employee
Engagement. The scoped seed preserves Events, Annual Budgets, Expenses and
Engagement Calendar. Check their original IDs and direct grants after seeding.
Each page uses POST under /api/v1/hrms/ with menu, op, company and payload.
Use read to load authorized actions and selection lists. The additional
engagement-budget-lines/ path accepts read and line for Annual Budgets.

| Menu | Route under /hrms/ | API resource |
|---|---|---|
| Engagement Category Master | engagement-category-master | engagement-masters/ |
| Event Type Master | event-type-master | engagement-masters/ |
| Expense Category Master | expense-category-master | engagement-masters/ |
| Reward & Recognition Master | reward-recognition-master | engagement-masters/ |
| Engagement Policy | engagement-policy | engagement-masters/ |
| Engagement Dashboard | engagement-dashboard | engagement-dashboard/ |
| Annual Budgets | annual-budgets | engagement-budgets/ |
| Monthly Budget Allocation | monthly-budget-allocation | engagement-allocations/ |
| Budget Approval | budget-approval | engagement-budget-approvals/ |
| Budget Revision | budget-revision | engagement-revisions/ |
| Events | events | engagement-events/ |
| Engagement Calendar | engagement-calendar | engagement-calendar/ |
| Festival Planning | festival-planning | engagement-events/ |
| Event Registration | event-registration | engagement-registrations/ |
| Event Attendance | event-attendance | engagement-attendance/ |
| Event Feedback | event-feedback | engagement-feedback/ |
| Expenses | expenses | engagement-expenses/ |
| Expense Approval | expense-approval | engagement-expense-approvals/ |
| Budget vs Actual | budget-vs-actual | engagement-dashboard/ |
| Announcements & Circulars | announcements-circulars | engagement-announcements/ |
| Birthdays & Work Anniversaries | birthdays-work-anniversaries | engagement-celebrations/ |
| Rewards & Recognition | rewards-recognition | engagement-recognition/ |
| Employee Appreciation | employee-appreciation | engagement-appreciation/ |
| Surveys & Polls | surveys-polls | engagement-surveys/ |
| Suggestion Box | suggestion-box | engagement-suggestions/ |
| Employee Welfare | employee-welfare | engagement-welfare/ |
| Engagement Reports | engagement-reports | engagement-reports/ |

## Configuration and acceptance

1. Confirm D08 with the business owners. Set a policy starting month (4 for April),
   ceiling (0 for unlimited policy ceiling) and anonymous response minimum (at least 3).
   Use synthetic data until the source workbook, reviewer authority, limits, contingency,
   eligibility and retention rules are approved. The original workbook was not opened.
2. Enter headcount, annual payroll CTC and a fixed base or payroll percentage.
   A positive rate overrides the base. Use 0 for a fixed base. Reserve is a percentage
   of the base. Compare a 500,000 base plus 5 percent reserve with a 525,000 total.
   The reserve stays outside spendable lines. No automatic payroll data import.
3. Enter fixed quantity times price, headcount times price or a percentage of payroll.
   Multiply by occurrences. Each line must match its twelve monthly amounts.
   The lines must equal the base. Confirm review, return, rejection and approval.
   The author cannot review or approve. Review and approval can use the same
   independent approver. Revisions copy lines and allocations and keep the same
   spending keys. Test lower limits against prior commitments. Close after year end
   with no outstanding events or revisions.
4. Link events or festivals to active lines. Times are entered in company time.
   Verify company, branch, department, grade, designation and employee audiences.
   Test capacity, withdrawal, cancellation, organizer attendance and feedback after
   the event. Event attendance does not alter regular attendance or payroll.
5. Test PDF invoice upload, independent approval, partial approved amounts,
   duplicate vendor references and a payment reference. Each open event reserves
   the higher of its estimate and approved spending. Closure releases unused estimates.
   The hard check is annual by line. Monthly phasing supports planning. Verify
   simultaneous requests on PostgreSQL using a final seat and a near-exhausted line.
   Payment recording does not initiate a transfer.
6. Check scheduled notices and pending readers, opt-in birthday and service dates,
   reward evidence and certificate access, appreciation moderation, named and
   anonymous surveys, suggestions and welfare requests. Anonymous survey participation
   and encrypted answers use separate rows. Structured answers are aggregated after
   closure. The latest active policy sets the minimum, with a fallback of five.
   Anonymous suggestions have no personal tracking. Timing and operational logs can
   still correlate submissions. Review privacy controls before real use.
7. Verify all 15 reports in Excel and PDF, date and financial year filters, leading
   zeroes, formula-like text, department and category scopes. Test browser role
   switching, DD-MM-YYYY controls, narrow screens and calendar dates. Check the
   existing encryption key and LibreOffice setup. PDF uploads use the existing
   size and signature checks. No external notification service is configured.

## Access and implementation boundaries

Use the existing HRMS role system. Company management requires a tenant HR or
administrator role or an explicit tenant menu grant, with the selected action.
Configure finance through explicit grants. The seed creates no finance accounts.
Check inherited permissions separately. Personal actions require a current linked
employee. Organizers manage assigned events for attendance and invoice entry.
Report access also checks the source menu. Inspect services/engagement_master.py
and services/engagement_service.py for command definitions and action mapping.

The application uses shared command forms, table, calendar, allocation grid,
survey response and chart components. Search and pagination run on the scoped
list in the browser. Check production volumes before broad deployment.
Owner tests are grouped in test_engagement_api.py, test_engagement_permissions.py
and test_engagement_calculation.py. Static checks alone do not establish runtime
correctness or deployment readiness.
