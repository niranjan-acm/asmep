# HRMS module

Backend only. Multi-tenant. Every endpoint lives under `/api/v1/hrms/`. Interactive docs: `/api/docs/`.

## Run it (no Docker, 2 minutes, SQLite)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py bootstrap_hrms --admin-password 'Admin@12345' --demo   # tenant + admin + demo users
python manage.py runserver                                              # http://localhost:8000
```
Run the tests: `pytest -q`. Browse the API: http://localhost:8000/api/docs/

## Run it (Docker: Postgres + Redis + Celery)
```bash
cp .env.example .env && make up && make demo
```
(`make demo` runs `bootstrap_hrms` inside the backend container.) Celery beat delivers the outbox events
(`hrms.leave.approved.v1`, `hrms.payslip.published.v1`, ...). Without Celery they simply stay queued.

## Demo logins (created by `--demo`)
| User | Password | Role | Reports to |
|---|---|---|---|
| admin | Admin@12345 | Admin | |
| hr1 | Demo@12345 | HR | |
| manager1 | Demo@12345 | Manager | |
| emp1, emp2 | Demo@12345 | Employee | manager1 |

## Try it with curl
```bash
B=http://localhost:8000/api/v1
tok() { curl -s $B/auth/token/ -H 'Content-Type: application/json' -d "{\"username\":\"$1\",\"password\":\"$2\"}" | python -c 'import sys,json;print(json.load(sys.stdin)["access"])'; }
EMP=$(tok emp1 'Demo@12345'); MGR=$(tok manager1 'Demo@12345'); HR=$(tok hr1 'Demo@12345')

# who am I
curl -s $B/hrms/me/ -H "Authorization: Bearer $EMP"

# employee applies for leave (pick a weekday)
CL=$(curl -s $B/hrms/leave-types/ -H "Authorization: Bearer $EMP" | python -c 'import sys,json;print([t["id"] for t in json.load(sys.stdin)["results"] if t["code"]=="CL"][0])')
curl -s -X POST $B/hrms/leave-requests/ -H "Authorization: Bearer $EMP" -H 'Content-Type: application/json' \
  -d "{\"leave_type\":\"$CL\",\"start_date\":\"2026-12-07\",\"end_date\":\"2026-12-07\",\"reason\":\"family\"}"

# manager approves (use the id returned above)
curl -s -X POST $B/hrms/leave-requests/<ID>/approve/ -H "Authorization: Bearer $MGR" -H 'Content-Type: application/json' -d '{"note":"ok"}'
```

## Biometric attendance
1. HR registers a device: `POST /biometric-devices/ {"name":"Gate 1"}` -> response contains `api_key` **once** (only a hash is stored).
2. The device (or its bridge software) pushes punches, no user login needed:
```bash
curl -X POST $B/hrms/biometric/punches/ -H "X-Device-Key: <api_key>" -H 'Content-Type: application/json' \
  -d '{"punches":[{"employee_code":"E003","timestamp":"2026-12-01T09:05:00+05:30"},
                  {"employee_code":"E003","timestamp":"2026-12-01T18:10:00+05:30"}]}'
```
Rules: first punch of the (company-timezone) day = check-in, last = check-out. Duplicates are ignored (safe to retry).
Status = present / half_day / absent from the shift's `full_day_minutes` / `half_day_minutes`; one punch = `incomplete`;
late = after shift start + grace. Approved regularizations and leave days are never overwritten by later punches.
Employees without a device can use `POST /attendance/punch/` (web check-in/out).

## Roles and permissions
| Capability | Admin / HR | Manager | Employee |
|---|---|---|---|
| Masters: company, department, designation, location, shift, leave types, holidays | read + write | read | read |
| Employees | all | self + whole reporting line | self |
| Employee private fields (DOB, address, personal email, emergency contact) | all | own only | own |
| Create / edit / offboard employee, create login, set role | yes (only Admin can grant Admin) | no | no |
| Edit own phone, address, emergency contact (`PATCH /me/`) | yes | yes | yes |
| Documents | all (+ verify) | own | own (upload/view) |
| Bank details | all, full number | own, masked | own, masked |
| Attendance records | all | self + team | self |
| Regularization: request | yes | yes | yes |
| Regularization / leave: approve or reject | all (never your own) | team only (never your own) | no |
| Apply / cancel own leave | yes | yes | yes |
| Leave balances | all (+ allocate year) | self + team | self |
| Salary structures | all, create | own | own |
| Payslips: generate / publish | yes | no | no |
| Payslips: view | all (drafts too) | own, published only | own, published only |
| Biometric devices | register / list / deactivate | no | no |
| Jobs | read + write | read | read |
| Applicants, hire | yes | no | no |

"Team" = everyone below the manager in the reporting line (direct and indirect). All of this is implemented in
`access.py` and covered by tests.

## Business rules worth knowing
- **Leave**: weekly offs (per company) and holidays are not counted. Paid leave types reserve balance on apply
  (`pending`), consume it on approval (`used`), and release it on reject/cancel. Unpaid types (LWP) have no limit.
  Overlapping requests and requests across two calendar years are rejected. Carry-forward is applied at allocation.
- **Payroll**: `paid_days = weekly offs + holidays + present days + half days x 0.5 + paid-leave days`
  (within the employment period). Working days with no attendance are loss-of-pay. Earnings are prorated by
  `paid_days / days_in_month`; percent deductions apply to prorated basic; fixed deductions are not prorated.
  Payslips are created as drafts, HR reviews, then publishes. Published payslips are immutable.
- **Offboarding** is blocked while the employee still has active direct reports; it cancels pending leave and disables the login.
- **Recruitment**: job -> open -> applicants -> screening -> interview -> offered -> hire (creates the Employee and
  closes the job when all openings are filled).
- Every state change writes an audit row and publishes a domain event (transactional outbox).

## Not included yet (deliberate)
Payslip PDF, statutory calculations (PF/ESI/TDS slabs: model them as salary components or a rules module),
night shifts that cross midnight, pro-rated leave allocation for mid-year joiners, optional holidays,
public careers page, onboarding checklists, encrypting bank numbers at rest, S3 storage for uploads.
