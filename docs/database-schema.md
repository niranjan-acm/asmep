# Database schema

## Source inventory supplement

The tables below are an earlier baseline. This update uses file names and
prior source reviews only. No live schema, row counts, migration state or
column constraints were inspected. Model names below identify Python files
under [HRMS models](../backend/modules/hrms/models/), not SQL table names.

| Area | Representative model files | Migration checkpoint |
|---|---|---|
| Hiring | recruitment.py, interview.py, offer.py, onboarding_statutory.py, onboarding_review.py, appointment.py | 0026 to 0028 for late onboarding |
| Attendance | attendance.py, attendance_policy.py, attendance_period.py | 0029 |
| Leave | leave_policy.py, leave_workflow.py, leave_ledger.py, leave_benefits.py | 0030 |
| Payroll | payroll.py, payroll_workflow.py | 0031 |
| Compliance | policy_assignment.py, compliance_statutory.py, confidential_case.py | 0032 |
| Engagement | engagement_event.py, engagement_expense.py, engagement_survey.py | 0033 |
| Exit | separation.py, exit_access.py, exit_clearance.py, final_settlement.py | 0034 |

Kernel model files cover common records, tenancy, accounts, events and audit.
Payment correction uses payment status and approval history. Preserve voided
references. Verify deployed mappings separately before using the older table
list for reporting. See [module coverage](MODULE-IMPLEMENTATION-TRACKER.md).

- Source files are the Django models in [kernel](../backend/kernel/) and [modules](../backend/modules/) and the SQLite database at `backend/db.sqlite3`.
- One tenant can own several companies. Each HRMS and project row belongs to one tenant.
- Business tables share a UUID primary key (`id`), `tenant_id`, `created_at` and `updated_at`.
- Django limits business queries to the current tenant. Without a tenant, the default manager returns no rows.
- Employees and projects support soft deletion through `is_deleted` and `deleted_at`.

## Main relationships

- A company has departments, locations, employees and holidays.
- A department can have a parent department and an employee as its head.
- An employee can report to another employee, link to one login, have one bank record and keep multiple documents.
- An employee can have many punches per day and one daily attendance record. Attendance can link to a leave request.
- A salary structure has multiple components. A payslip can reference the structure used for that month.
- A job posting has many applicants. An applicant can link to one employee after hiring.
- Projects are tenant scoped. The earlier project field list predates PMG migration 0002. Verify company and branch links against the target schema.

## Shared tables

| Table | Purpose |
| --- | --- |
| `tenancy_tenant` | Tenant name, unique slug and active flag |
| `accounts_user` | Login, unique username, role and optional tenant |
| `audit_auditlog` | Append-only history of actions, actors, affected records and JSON changes |
| `events_outboxevent` | Queued events, JSON payloads, processing time, retries and errors |

- Audit and event tables store tenant UUIDs without foreign keys.
- Django manages groups, permissions, sessions, admin logs, content types and migration history.

## Business tables

- Each row lists selected fields. Shared columns are omitted.
- Unique keys apply within a tenant unless marked global. A dash means no extra unique key.

### Organization

| Table | Key fields | Unique key |
| --- | --- | --- |
| `hrms_company` | `tax_id`, `name`, `legal_name`, `registration_number`, `email` | `name` |
| `hrms_department` | `company_id`, `head_id`, `parent_id`, `name`, `code`, `is_active` | `company_id`, `code` |
| `hrms_location` | `company_id`, `name`, `address`, `city`, `state` | `company_id`, `name` |
| `hrms_designation` | `name`, `level`, `is_active` | `name` |
| `hrms_shift` | `name`, `start_time`, `end_time`, `grace_minutes` | `name` |

### Employees

| Table | Key fields | Unique key |
| --- | --- | --- |
| `hrms_employee` | `employee_code`, `user_id`, `company_id`, `department_id`, `designation_id`, `location_id`, `shift_id`, `reports_to_id` | `employee_code` (excluding deleted rows) / `user_id` (global) |
| `hrms_employeedocument` | `employee_id`, `uploaded_by_id`, `doc_type`, `title`, `file`, `expiry_date` | - |
| `hrms_bankdetail` | `employee_id`, `account_holder_name`, `bank_name`, `account_number`, `ifsc_code` | `employee_id` (global) |

### Attendance

| Table | Key fields | Unique key |
| --- | --- | --- |
| `hrms_biometricdevice` | `location_id`, `name`, `serial_number`, `key_hash`, `is_active` | `key_hash` (global) |
| `hrms_attendancepunch` | `device_id`, `employee_id`, `punched_at`, `source` | `employee_id`, `punched_at` |
| `hrms_attendance` | `employee_id`, `leave_request_id`, `date`, `check_in`, `check_out`, `work_minutes` | `employee_id`, `date` |
| `hrms_attendanceregularization` | `reviewed_by_id`, `employee_id`, `date`, `requested_check_in`, `requested_check_out`, `reason` | - |

### Leave

| Table | Key fields | Unique key |
| --- | --- | --- |
| `hrms_leavetype` | `name`, `code`, `annual_quota`, `is_paid` | `code` |
| `hrms_leavebalance` | `employee_id`, `leave_type_id`, `year`, `allocated`, `carried_forward`, `used` | `employee_id`, `leave_type_id`, `year` |
| `hrms_leaverequest` | `decided_by_id`, `employee_id`, `leave_type_id`, `start_date`, `end_date`, `is_half_day`, `days` | - |
| `hrms_holiday` | `company_id`, `date`, `name`, `is_optional` | `company_id`, `date` |

### Payroll

| Table | Key fields | Unique key |
| --- | --- | --- |
| `hrms_salarystructure` | `employee_id`, `effective_from`, `basic` | `employee_id`, `effective_from` |
| `hrms_salarycomponent` | `structure_id`, `name`, `kind`, `calc_type`, `value` | - |
| `hrms_payslip` | `employee_id`, `salary_structure_id`, `period_year`, `period_month`, `net_pay`, `status` | `employee_id`, `period_year`, `period_month` |

### Recruitment

| Table | Key fields | Unique key |
| --- | --- | --- |
| `hrms_jobposting` | `department_id`, `designation_id`, `hiring_manager_id`, `location_id`, `title`, `employment_type`, `openings`, `description` | - |
| `hrms_applicant` | `employee_id`, `job_id`, `full_name`, `email`, `phone`, `resume` | `job_id`, `email` / `employee_id` (global) |

### Projects

| Table | Key fields | Unique key |
| --- | --- | --- |
| `pmg_project` | `code`, `name`, `description`, `status` | `code` (excluding deleted rows) |

## Module coverage

- The module inventory found no numbered Procurement or Disciplines migrations. Physical database tables were not checked.
