# Phase 2 organization masters

Reviewed 2026-12-19 against [ASMEP HRMS database design v1.4](ASMEP-HRMS-Database-Design-v1.4.docx), the [field inventory](HRMS-DATABASE-GAP-ANALYSIS.md), the [implementation plan](HRMS-IMPLEMENTATION-PLAN.md) and current HRMS models. This is a source comparison. No live database was inspected.

| Phase | Master | Reuse and gaps |
| --- | --- | --- |
| 2.1 | Company | Extended Company in place. See the mapping below. Migration and database acceptance pending. |
| 2.2 | Branch and location | Keep Location for work locations. Design a distinct Branch with company, code, name, address, city, state, country, postal code, contact details, head and head office flag. Add branch and project references, location code, type, geofence and timezone to Location. Confirm how existing Branches navigation should split. |
| 2.3 | Department | Reuse Department company, code, name, parent and head. Add description and review company consistency for parent and head. |
| 2.4 | Designation | Preserve Designation name, level and existing tenant uniqueness during transition. Plan company, designation code and description. Confirm company-specific uniqueness before backfill. |
| 2.5 | Grade | New company-owned master for code, name, level and description. Keep designation level separate. |
| 2.6 | Project site | Reuse the PMG project identity through its interface and link work locations by ID. Confirm project ownership, company, branch, client and manager mapping before adding any site table. |
| 2.7 | Shift | Extend Shift with company, code, break and working minutes, night, overnight and flexible flags and description. Preserve existing grace and full-day and half-day thresholds. |
| 2.8 | Holiday | Keep Holiday date, name, company and optional flag. Add a calendar with company, code, name, year and description. Plan calendar link, holiday type, paid flag and description. Review existing company/date uniqueness for multiple calendars. |
| 2.9 | Financial year | The design uses financial_year on tax declarations and budgets. A separate master requires a decision on company scope, boundaries and closures. No standalone table added. |

## Company Master

Use HRMS > Core Master Setup > Company Master at `/hrms/companies`. The screen needs an active role session, HR management access and Core Master Setup view. Create and edit follow the parent actions. The existing companies endpoint handles list, create and partial update. The menu is derived from the parent code without reseeding. Deploy the updated navigation API and frontend together.

| Design field | Implementation |
| --- | --- |
| company_name | legal_name |
| display_name | name |
| registered_address | address |
| email, phone | Existing fields |
| company_code, cin, gstin, pan, tan, website, logo, incorporation_date | Added in HRMS migration 0007_company_master |

Preserve registration_number and tax_id without guessing identifier mappings. The logo stores a path. The UI requires a code for new entries. Old clients and existing rows may omit it. Codes are normalized to uppercase and nonempty codes are unique within a tenant. The existing name uniqueness remains. Display name and phone retain the existing 200 and 32 character limits for compatibility. Identifier checks validate length and allowed character classes only.

## Release checks

1. Review and apply migration 0007 in an authorized database before serving the new code. Check legacy rows without codes and existing company references.
2. Run the company tests in modules/hrms/tests/test_master_edits.py. Verify duplicate code handling within and across tenants, audit redaction and HR permissions.
3. Verify navigation, list, detail, creation, editing, status toggles and weekly days off with test accounts. Confirm role assignments scoped to inactive companies behave as intended.
