# Global role access and session switching

## Organization role catalogue

ASMEP-RBAC-005 defines [34 reusable roles](../backend/kernel/accounts/organization_roles.py)
plus two protected roles managed separately by navigation activation. An active
tenant administrator is required. The command uses the first active administrator
by primary key as the audit actor. The owner can preview from the backend directory
with the intended tenant UUID.

```bash
python manage.py seed_organization_roles --tenant TENANT_UUID --dry-run
```

Review the missing list, protected role warnings and conflicts before the owner
chooses to run the same command without --dry-run. Nonconflicting missing roles
are created even when other entries conflict. Existing names, codes, inactive
rows and permission records are preserved. Each creation records an audit event.
Repeat the preview to check remaining differences.

ADMIN is a reusable role label. It grants no built-in administrator authority.
SUPER_ADMIN and EMPLOYEE remain under the existing activation workflow.
The organization command never activates navigation, maps users or grants
permissions. Review each assignment and its scope independently of grade,
designation and reporting manager.

## Current access behavior

The original RBAC-004 notes below describe an earlier release. The web
[Global management screens](GLOBAL-MANAGEMENT.md) now include permission
editing. Branch is an assignment scope in the model and HRMS scope checks.
Test branch ownership separately for each resource. A branch grant alone
does not establish coverage across modules.

Use the [dashboard guide](DASHBOARD-INTEGRATION.md) to interpret configured
permissions, assignment counts and security placeholders. Role inheritance
is not configured. Menu rule inheritance is distinct from role hierarchy.

Reviewed 18 December 2026. This guide covers ASMEP-RBAC-004. The owner runs database operations. The code and schema can be reviewed before tenant activation.

## Data model

| Model | Purpose |
| --- | --- |
| accounts.AccessRole | Reuses hrms_accessrole, its UUIDs and permissions JSON. Adds code, description, is_system and is_active. |
| accounts.ModuleMaster | Adds icon. module_code stays stable. |
| accounts.MenuMaster | Adds menu_code. A null parent identifies a menu. One child level represents submenus. |
| accounts.UserRole | user_role binds one login to a role, scope, optional scope UUID, validity interval and default flag. |
| accounts.RolePermission | role_permission gives view, add, edit, delete and approve flags. A null menu targets the whole module. |
| accounts.UserRoleSession | user_role_session tracks the selected assignment, version, expiry and revocation per login. |

The accounts 0005 and hrms 0006 migrations transfer role model ownership in Django state. Existing HRMS references and the many-to-many table retain the same role IDs. Review any external code, Django content types or grants using the former hrms.accessrole model label before rollout. Keep historical migrations intact.

## Owner rollout

1. Back up the target and rehearse on an isolated disposable database. Review the migration plan including any pending Phase 1.1 operations. Verify existing role IDs and employee mappings before and after.
2. Review enabled users by tenant. Confirm at least one active tenant admin with the existing admin login role. Resolve duplicate role names, reserved codes, duplicate labels and disabled management menus first.
3. Apply the reviewed migrations. Restart the web and API services together. The existing access model remains available to tenants without the system EMPLOYEE marker.
4. Preview navigation, then seed it. Preview reports reference counts. It does not simulate all database constraints.
5. Review access changes before the separate activation step. Activation provisions a tenant-wide Super Admin assignment for existing active admins and a self assignment for active linked employee logins. System role names are Employee and Super Admin. The command preserves matching rows. Review any existing role with these names before running it.
6. Sign in again after activation. Use an administrator to create assignments and permissions for remaining roles. Existing HRMS delegated grants are retained for compatibility but are not merged into the new active role. HR, manager and other custom permissions require explicit setup. Non-employee accounts need an explicit valid default unless provisioned as an admin. Plan this handover before enabling a tenant. Existing JWTs without a role session stop working on activation.
7. Check access in two independent logins. Verify the old access and refresh pair is rejected after switching, the second login remains unchanged and expired or revoked assignments fail closed. Review audit records without logging tokens.

Owner commands from backend, with the intended environment selected:

```sh
python manage.py migrate --plan
python manage.py migrate
python manage.py seed_navigation --tenant TENANT_UUID --dry-run
python manage.py seed_navigation --tenant TENANT_UUID
python manage.py seed_navigation --tenant TENANT_UUID --activate
```

## API workflow

Use the existing bearer token login. The [OpenAPI contract](../contracts/openapi/schema.yaml) lists request fields and CRUD routes.

| Request | Result |
| --- | --- |
| POST /api/v1/auth/token/ | New login. A valid default wins, followed by the Employee self assignment. |
| GET /api/access/my-roles/ | Valid assignments and the current assignment ID |
| POST /api/access/switch-role/ | Submit assignment_id. Replace both tokens together. |
| POST /api/v1/auth/token/refresh/ | Retains the selected role within the original session lifetime |
| GET /api/access/navigation/ | Filtered module and menu tree. Actions are keyed by resource UUID. subMenuIds follows subMenus order. |
| POST /api/v1/auth/logout/ | Revokes the current session |

Tenant administrators can manage roles, modules, menus, sub-menus, role-permissions and user-roles under /api/access/. Use collection GET and POST, then detail GET, PATCH, PUT and DELETE. DELETE deactivates the record. Assignment revocation is terminal. Keep resource codes stable.

Example for a project-specific role:

1. Create a role with code SITE_ENGINEER and name Site Engineer.
2. Select the PMG module and project-master child ID. Create a role permission with can_view enabled. Select additional resources individually as needed.
3. Create a user-role with the login UUID, role UUID, scope_type project and scope_id set to the project UUID. Set is_default only if this assignment should win on a fresh login.
4. Switch using the returned assignment UUID. Verify the projects list is limited to that project. Project-scoped grants cannot create projects.

## Enforcement and boundaries

- Submenu rules override parent rules. Parent rules override module rules. Missing rules deny access. Explicit false flags on a matching rule take precedence. Deactivating a rule restores inheritance.
- The session selects exactly one assignment. Scope checks and existing business restrictions apply in addition to action flags. A menu entry alone does not authorize a business action.
- Supported scopes are self, team, department, company, project and tenant. Branch scope needs a dedicated source of ownership. Project validation uses the PMG interface.
- The web header loads available assignments. A successful switch replaces the token pair, clears cached queries and reloads the dashboard. Preview is restricted to development without an active role session.
- The existing HRMS profile, password and personal photo endpoints are account operations. Device authentication and Django admin remain separate. Global management is available via the API. No dedicated Global permission editor is included.
- The seed manifest is an English JSON snapshot of the five modules in the [reference](ui-reference/ASMEP-UI-Preview.html). Keep its stable codes and API resource mapping in sync with future changes.

## Verification

Run the following only in an approved isolated test environment. Django tests may create and remove a test database.

```sh
pytest modules/hrms/tests/test_role_sessions.py modules/hrms/tests/test_scoped_access.py modules/hrms/tests/test_rbac_alignment.py -q
pytest -q
```

For browser acceptance, use a real tenant admin, a linked employee with multiple roles, and a second tenant. Check permission changes on refresh, project boundaries, tenant isolation, session expiry, role revocation, default selection, logout and mobile header usability.
