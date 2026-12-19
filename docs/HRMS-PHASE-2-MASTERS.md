# Phase 2 HRMS masters

19 December 2026 · ASMEP-ORG-021

See the [field tracker](HRMS-IMPLEMENTATION-TRACKER.md). This guide supersedes the Company-only navigation instructions in the [earlier gap review](PHASE-2-ORGANIZATION.md).

## Owner rollout

Only use these commands in an authorized environment with the project environment activated. Start with a reviewed backup and an isolated staging rehearsal. Run from backend. Replace TENANT_UUID with one approved tenant at a time.

```sh
python manage.py migrate --plan
python manage.py migrate
python manage.py seed_navigation --tenant TENANT_UUID --dry-run
python manage.py seed_navigation --tenant TENANT_UUID
python manage.py seed_hr_masters --tenant TENANT_UUID --dry-run
```

For approved employment defaults only, run `python manage.py seed_hr_masters --tenant TENANT_UUID`. This creates missing codes for five employment types and six statuses. Review the terminal flags for Resigned, Terminated and Retired first. Existing values remain unchanged.

- Migration dependencies include accounts 0006 for branch scope, PMG 0002 and HRMS 0007 through 0009. The newly introduced DocumentType table reaches its final name in 0009. Check that no unrelated table uses either name. Do not stop at 0008.
- For tenants already using RBAC, the navigation command adds missing entries by code. It requires an existing tenant administrator. Omit the activation flag during this update. Review inherited permissions and existing grants before exposing new screens.
- Deploy API and web together. Rebuild the web app using the normal deployment workflow and sign in again. Check HRMS > Core Master Setup and the Global permission matrix. Until migrations and navigation are applied, the new screens may be unavailable.
- Check counts, existing IDs, references and roles per tenant. No branch backfill is automatic. Map existing employees through authorized HR updates. Do not infer branch membership from an address.

## Interfaces

The shared directory is under frontend/apps/web/src/app/CompanyMaster.tsx. Configuration is in src/config/masters.ts and common controls are in frontend/packages/ui/src/MasterControls.tsx. Search, sort, status counts and display pagination operate on paged API results loaded in the browser. The form warns on Cancel, Back and browser unload when edited. History displays field names, actor, time and action. No raw field values are returned by the history endpoint.

| Master | HRMS permission code | Web route | REST list and create |
| --- | --- | --- | --- |
| Company | company-master | /hrms/companies | /api/v1/hrms/companies/ |
| Branch | branches | /hrms/masters/branches | /api/v1/hrms/branches/ |
| Department | departments | /hrms/masters/departments | /api/v1/hrms/departments/ |
| Designation | designations | /hrms/masters/designations | /api/v1/hrms/designations/ |
| Grade | grades | /hrms/masters/grades | /api/v1/hrms/grades/ |
| Employment Type | employment-types | /hrms/masters/employment-types | /api/v1/hrms/employment-types/ |
| Employee Status | employee-statuses | /hrms/masters/employee-statuses | /api/v1/hrms/employee-statuses/ |
| Project | project-sites | /hrms/masters/projects | /api/v1/pmg/project-masters/ |
| Work Location | work-locations | /hrms/masters/locations | /api/v1/hrms/locations/ |
| Document Type | document-types | /hrms/masters/document-types | /api/v1/hrms/document-types/ |
| Relationship | relationships | /hrms/masters/relationships | /api/v1/hrms/relationships/ |
| Qualification | qualifications | /hrms/masters/qualifications | /api/v1/hrms/qualifications/ |
| Skill | skills | /hrms/masters/skills | /api/v1/hrms/skills/ |

Use GET or PATCH on the ID path and GET on the ID/history/ path. The UI sends an isolated is_active change. Deactivation uses the delete permission and reactivation uses edit. Approve remains reserved for approval workflows. No hard delete control is exposed. HR management and active menu rights gate the screens. Reference choices also require access to their source lists. The existing PMG project endpoints remain separate and use the same project IDs.

## Data rules

- Existing tenant ownership and UUIDs remain in place. Branch, department, designation, grade and location codes are scoped by company. Existing designation names and PMG project codes keep tenant-wide uniqueness. Legacy optional codes and references are retained for compatibility.
- Each company can have one active head office. Heads must be employees of the same company. Parent cycles and conflicting links are rejected. Location checks both coordinates and a positive radius when geofencing is enabled. Office, site and client are supported.
- PMG links use UUIDs validated through public module interfaces. A project with a branch must match the work location branch. Existing end_date is not automatically reclassified. A branch role uses the selected employee branch for scoped directory access. Inactive branches invalidate these assignments. Other master access remains tenant-scoped.
- The Phase 2 lookup tables do not rewrite existing employment choices, payroll, document upload behavior or status transitions. The logo remains a file path. Generic HR settings remain available for older workflows.

## Verification and recovery

Run the organization tests in modules/hrms/tests/test_organization_masters.py with synthetic fixtures. Check all screens as an administrator, as read-only HR and as an employee. Recheck cross-company links and inactive selections on staging. Verify branch role switching and review audited changes. Confirm no duplicate codes after repeated seed execution.

If rollout is interrupted, pause affected writes, retain migration state and reconcile new-only data before restoring compatible application code. Preserve all records. Review restored navigation and grants before reopening access.
