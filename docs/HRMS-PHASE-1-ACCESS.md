# Phase 1 · Super Admin and access control

## Phase 1.1 schema additions (17 December 2026)

The following changes are in source. Deployment and database verification are pending.

| Django model | Table | New columns |
| --- | --- | --- |
| accounts.ModuleMaster | module_master | module_code, module_name, is_active, sort_order |
| accounts.MenuMaster | menu_master | module_id, parent_id, label, url_name, icon, sort_order, is_active |
| accounts.MenuPermissionMapping | menu_permission_mapping | menu_id, permission_id |
| hrms.ScopedRole | hrms_scopedrole | user_id, group_id, branch_id, project_id, is_active |
| audit.AuditLog | audit_auditlog | target_user_id |

Each new navigation table also inherits id, tenant_id, created_at and updated_at. Module codes and menu-permission pairs are unique within a tenant. Navigation metadata grants no access. Future navigation writers must check tenant ownership of related module, parent and menu records.

New grants capture the employee login. Older grants with a null user_id still follow the employee login. Mismatched login references and inactive or revoked grants cannot authorize access. Always check revoked_at because is_active defaults to true even on historical rows. Revoking a grant now clears is_active. AccessRole remains authoritative. No automatic Django group mapping or data backfill runs. Branch and project UUIDs are reserved and cannot authorize access until those scopes are implemented.

Access and login audit events can record a target separately from the actor. Previous audit records remain unchanged. The existing API contract is unchanged.

Use the [implementation plan](HRMS-IMPLEMENTATION-PLAN.md) for release dependencies. This is the implemented policy for review under D02. Tenant Super Admin is the existing admin role. It has no cross-tenant privileges.

## Operator walkthrough

1. Bootstrap a new tenant with the existing bootstrap_hrms management command using unique credentials supplied securely. Password validation and an audit entry apply to the administrator. Keep demo mode out of production. Existing installations retain their accounts.
2. Open HRMS → Super Admin to review employee login counts and the latest 50 security events. Employee counts exclude departed staff and standalone bootstrap administrators. Use Employees for login creation, base role changes and password recovery.
3. Create a role under Roles & permissions. For scoped use choose only employee.view, leave.approve and/or attendance.approve. Open an employee with an active login, choose Scoped roles and select a scope and optional local start/end. The server checks a half-open interval from the inclusive start until the exclusive expiry. Overlapping grants for the same role, person and scope are rejected.
4. Revoke a scoped role from its row. Check for other active grants, base role privileges and tenant-wide extras. All are additive. To restrict a former tenant-wide reviewer, remove the broad grant too. The existing tenant-wide form replaces only its own assignments. Recheck access on the next request and reload the profile to refresh navigation.
5. For a lost password, verify the employee before selecting Reset password. This invalidates the old password and JWT access immediately. Privately provide the displayed one-time code. The employee chooses Forgot password, enters username, code and a new password. Codes expire after 15 minutes. Reissuing replaces the earlier code. Self reset and staff/superuser resets through this action are blocked. No email or SMS is sent.

## Permission matrix

| Operation | Existing behavior retained | Phase 1 enforcement |
|---|---|---|
| Roles, login creation, base roles and grants | Tenant Admin only | Admin dashboard, scoped assignments, recovery and audit are also admin-only. No self elevation via a scoped assignment. |
| Employee list and detail | Own record, manager hierarchy, department head's departments, HR/Admin, tenant directory rights including CEO/director | Add scoped directory union. Private personal fields stay restricted. Scope never grants profile edits. |
| Edit employee | HR/Admin, or personal fields via me | Unchanged. Directory grants confer no write access. |
| Leave and attendance | Self-service, manager/head relationships, HR/Admin and existing approval grants | Read and approval both recheck relevant scope. Self-approval denied. No extra leave balance visibility. |
| Documents and bank | Own or HR/Admin. Owner sees masked bank number. | Protected downloads recheck the record. Bank reads and file access are logged. Directory rights do not grant access. |
| Profile photos and resumes | Previously linked to media URLs | Own photo through me/photo and resume via recruitment-authorized applicant endpoint. Serve private storage only through authenticated APIs. |
| Salary and payslips | Salary structure self or HR/Admin. Published personal slips, HR/Admin or explicitly delegated payroll access | No scoped payroll delegation. Payslip reads are audited. Keep D02 finance separation under review. |
| Other capabilities | Existing tenant role policies | Scoped grants cannot authorize payroll, recruitment, employee creation or login management. No generic export or POSH endpoints exist in Phase 1. Future handlers must check scope at execution and download. |

Self resolves to the linked employee. Team follows direct and indirect reports. Company and department use active masters in the current tenant. Department also requires matching company. Branch and project grants are rejected until trustworthy assignments exist. The application uses existing tenant roles and permission codes. It does not grant business privileges through unscoped Django groups or navigation visibility.

## Deployment checks

- Apply the existing HRMS photo migration 0003 before 0004_scoped_roles. This new migration adds a table and constraints. Legacy EmployeeAccess records keep their tenant-wide meaning. Review those grants before rollout.
- Use private media storage. Remove any separate public web-server or bucket routes for employee documents, photos and resumes. File links require authentication. Use a production signing secret and HTTPS.
- Smoke-test with separate tenants and an actual manager hierarchy, including expired and revoked assignments. Verify HR approval boundaries, audit redaction and recovery with synthetic accounts.
- During rollback stop new grants and restrict affected endpoints. Retain the grant table and audit history. A prior application version cannot enforce the new scoped roles or private file routes.
