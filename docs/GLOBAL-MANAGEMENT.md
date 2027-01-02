# Global management

## Organization roles and menu labels

Use Role Management to review the [organization catalogue](GLOBAL-RBAC.md#organization-role-catalogue)
after owner provisioning. Compare role codes before assigning permissions.
Different job titles can share a role. The roster can contain additional custom
roles, so 36 is the catalogue size, not a required tenant total.

The HRMS sidebar and breadcrumb display Attendance Management for both
the current static label and the legacy Attendance & Shift Management label.
Shifts remains a child. Existing menu identities and grants are unchanged.
Backend navigation manifest alignment remains pending.

## Access Control Center

Select Global to open its dashboard. Role Management is the displayed
parent and breadcrumb. Keep the underlying menu identity and permissions.
The dashboard requires management access and a Global assignment with
appropriate screen rights. Verify the active assignment before comparing
the user directory with the [dashboard](DASHBOARD-INTEGRATION.md).

Check that changing roles clears cached results. Create role, Map menu
and Add user open existing screens. The dashboard never grants access
through the visibility of a shortcut. Failed login counts are placeholders
until a verified source is available. Review [acceptance](TESTING-CHECKLIST.md).

Open Global with an active Super Admin assignment. The web app uses the shared header, sidebar and role session. Deploy the API and web app together. No migration or reseed is required for an already activated tenant with the standard Global navigation.

| Menu | What to check |
| --- | --- |
| Role Management > Roles | Add a test role with a unique code. Edit the description and toggle active status. System roles are read-only. |
| Roles > Audit history | Check actor, action, time and record ID after a change. Raw change data is excluded. |
| Role Hierarchy | Review enabled assignment counts by scope. Roles are independent. No role inheritance is configured. |
| User Management > Users | Search by username. Signed in means at least one open, unexpired role session. It does not indicate recent activity. |
| Users > Sessions | Check current and other sessions. Only revoke a disposable test session with approval. The current session uses Sign out. |
| User Role Mapping | Choose a user, role and scope. Select a project, department or company when required. Configure validity in local time and optionally select the login default. Check the scope label after saving. |
| Module & Menu Setup | Edit names, icons, order and status. Create parent menus before submenus. Existing hierarchy and codes are fixed. A new menu needs a corresponding app route to open a new page. |
| Permission Management | Select a role and module. Module Permission sets the default. Menu Permission sets menu and submenu exceptions. Action Permission shows all levels. |

Save each permission row separately. An explicit rule replaces all five inherited actions. Clear View and save to deny access. Inherit disables the override and restores the nearest active parent rule. Check assignment scope separately. Super Admin rules are protected.

## API additions

All paths are relative to `/api/access/`. Lists use page numbers.

| Method | Path | Required Global permission |
| --- | --- | --- |
| GET | `users/` | Users view |
| GET | `sessions/` | Users view |
| POST | `sessions/{id}/revoke/` | Users edit |
| GET | `audit/` | Roles view |

All four require an active tenant administrator session. Navigation includes module and submenu codes. The assignment list includes scope labels. Audit history uses server pagination. Other screens load paged reference data and filter in the browser.

## Acceptance checks for an approved test tenant

- Sign in as an employee. Verify Global is inaccessible and the admin endpoints deny access.
- Verify tenant isolation for all lists and session revocation.
- With a separate test login, confirm Employee fallback, configured login default, switching roles and invalidation of revoked access and refresh tokens.
- Verify the permission matrix after reload and compare navigation and protected actions under each test assignment.
- Check desktop and mobile layouts after rebuilding the frontend.
