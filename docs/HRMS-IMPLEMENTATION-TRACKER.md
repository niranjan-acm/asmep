# HRMS implementation tracker

## Current handoff, 26 December 2026

Phase 2 masters and Phase 3 employee workflows including Excel import are implemented
locally. Phase 4 includes recruitment through offer verification. Continue with
[REC-007A-2](DEVELOPMENT-RESUME.md). See the [recruitment tracker](HRMS-RECRUITMENT-TRACKER.md)
for verification limits and the revised onboarding plan.

## Historical Phase 2 checkpoint

19 December 2026 · Phase 2 · ASMEP-ORG-021

[Implementation plan](HRMS-IMPLEMENTATION-PLAN.md) · [Rollout and verification](HRMS-PHASE-2-MASTERS.md) · [Phase 0 inventory](HRMS-DATABASE-GAP-ANALYSIS.md)

All 13 rows have a local model, management API, screen, menu action mapping and automated API coverage. Existing names below are physical database names. Django foreign keys use an _id column. Each row has a tenant, UUID, active flag, timestamps and nullable creator and modifier references. Historical actor IDs remain unknown where no evidence exists.

| Design target | Physical table | Model and field mapping | Deployment |
| --- | --- | --- | --- |
| company_master | hrms_company | Company keeps name, legal_name and address for display, registered name and registered address. Added company_code, cin, gstin, pan, tan, website, logo and incorporation_date in 0007. | Verify identifiers |
| branch_master | branch_master | Branch adds company, branch_code, branch_name, address, city, state, country, postal_code, email, phone, branch_head and is_head_office. | Map employee branches |
| department_master | hrms_department | Department keeps code, name, parent, head and company. Adds description and protected parent. | Review old hierarchies |
| designation_master | hrms_designation | Designation keeps name and level. Adds company, designation_code and description. | Map legacy company and codes |
| grade_master | grade_master | Grade adds company, grade_code, grade_name, grade_level and description. | Review HR values |
| employment_type_master | employment_type_master | EmploymentType adds type_code, type_name and description. | Optional defaults |
| employee_status_master | employee_status_master | EmployeeStatus adds status_code, status_name, is_terminal and description. | Confirm lifecycle rules |
| project_master | pmg_project | Project keeps code, name, dates and status. Adds company_id, branch_id, client_name, project_manager_id, expected_end_date and actual_end_date. | Map legacy links and end_date |
| work_location_master | hrms_location | Location keeps company, name, address and regional fields. Adds branch, project_id, location_code, location_type, latitude, longitude, geofence_radius, geofence_enabled and timezone. | Map legacy sites |
| document_type_master | document_type_master | DocumentType adds document_code, document_name, category, is_mandatory, requires_verification, requires_expiry_date, allowed_file_types, max_file_size_mb and description. | Confirm document policy |
| relationship_master | relationship_master | Relationship adds relationship_code, relationship_name and description. | Review HR values |
| qualification_master | qualification_master | Qualification adds qualification_code, qualification_name, qualification_level and description. | Review HR values |
| skill_master | skill_master | Skill adds skill_code, skill_name, skill_category and description. | Review HR values |

## Next work

- Validate migration and navigation on an approved staging copy. Check existing codes and duplicate or missing links before any backfill.
- Get HR approval for identifiers, values, project date meanings and employee mappings. No employee status or type conversion has been performed.
- Phase 3 covers the employee master and supporting records. Phase 5 owns attendance enforcement and calendar policy.

## Phase 3 Group 1 | 21 December 2026

[Employee profile plan and rollout](HRMS-PHASE-3-EMPLOYEE.md). Batches 3A to 3E have local
models and service checks in HRMS 0010. Owner reported migration 0010 applied. All 103 isolated HRMS tests passed including nominee encryption. Deployment key configuration remains unverified.
API, UI and import follow in later batches.

## Phase 3 Group 2 | 21 December 2026

3F through 3I models and services implemented locally. [Migration and key handoff](HRMS-PHASE-3-EMPLOYEE.md).
HRMS 0011 and 0012 pending owner deployment. Next is 3J APIs and role checks.

## Phase 3 Group 3 | 21 December 2026

3J through 3L implemented locally. Owner confirmed 0011 and 0012. Migration 0013 and staging UAT
are pending. See [Group 3 rollout and access](HRMS-PHASE-3-EMPLOYEE.md). Next is Excel import.

## Phase 3 Group 4 | 24 December 2026

- [x] 3M local Excel template, validation, confirmation, cancellation and history.
- [x] Owner exercised all four modes and checked batch outcomes.
- [x] Owner-run employee import regression passed with 257 tests and 54 JWT warnings in 36.61 seconds.
- [ ] Review the test signing key and finish the [remaining import checks](HRMS-EMPLOYEE-IMPORT.md#remaining-checks).
- [ ] Verify deployment prerequisites, legacy reconciliation and 3N staging sign-off.

## Phase 4 | Recruitment and onboarding | 24 December 2026

- [x] REC-001D documented the [Phase 4 baseline](HRMS-PHASE-4-RECRUITMENT.md).
- [x] REC-002 added recruitment source and interview type models, API routes, seeds and web definitions.
- [x] Owner reported REC-002 migration 0015, 26 passing tests, typechecks and UI review.
- [x] REC-003 added manual vacancies, employee visibility, history and draft-only hiring.
- [ ] Complete [REC-003 owner checks](HRMS-PHASE-4-RECRUITMENT.md#rec-003-owner-verification) and verify the refreshed contract and client.
- [ ] Follow the [recruitment tracker](HRMS-RECRUITMENT-TRACKER.md) for delivery and verification.
- [ ] Resolve offer sequencing, privacy, compensation and checklist decisions before dependent features.
- Phase 3 rollout checks remain open. Phase 4 planning does not close those checks.

- [x] REC-004A-J implemented candidate entry, local resume suggestions, review and private versions.
- [ ] Run [REC-004 owner verification](HRMS-PHASE-4-RECRUITMENT.md#rec-004-owner-verification) before rollout.

- [x] REC-005A-K added job application stages, scheduling, individual feedback and invitation history.
- [ ] Complete [REC-005 owner checks](HRMS-PHASE-4-RECRUITMENT.md#rec-005-owner-verification).
