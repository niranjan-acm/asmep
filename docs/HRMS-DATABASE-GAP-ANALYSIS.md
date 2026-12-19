# HRMS database gap analysis

**Phase 1.1 update, 17 December 2026.** The counts and mappings below preserve the Phase 0 baseline. See the [Phase 1.1 schema additions](HRMS-PHASE-1-ACCESS.md) for the three navigation tables and six added columns now defined in source. Existing table and column names are unchanged. Database state remains unverified.

17 December 2026 · Phase 0 · Proposed mapping for review

Read with the [implementation plan](HRMS-IMPLEMENTATION-PLAN.md) and [database design v1.4](ASMEP-HRMS-Database-Design-v1.4.docx). This is a comparison of Django model metadata and document fields. It makes no claim about populated rows, applied migrations or production access controls. Source files are local inputs. Keep completed forms, sample payslips and real identifiers out of public repositories and fixtures.

## Scope and counting

| Area | Specified tables | Current baseline | Action |
|---|---:|---|---|
| Shared RBAC | 10 | User, Django auth, AccessRole, EmployeeAccess, AuditLog | Reuse auth, add scoped grants and event coverage. Three navigation tables optional. |
| 01 Core HR | 14 | Company, Department, Designation, Location, Employee and PMG Project | Extend masters and map employee references. See ten additional proposals below. |
| 02 Recruitment | 22 | JobPosting and Applicant | Separate person, vacancy, application and onboarding. |
| 03 Attendance | 19 | Shift, Holiday, BiometricDevice, AttendancePunch, Attendance, AttendanceRegularization | Add policy, location approval, roster and period close. |
| 04 Leave | 13 | LeaveType, LeaveBalance, LeaveRequest | Reconstruct opening balances and start a ledger. |
| 05 Payroll | 18 | SalaryStructure, SalaryComponent, Payslip, BankDetail | Separate templates, revisions, runs, entries and payments. |
| 06 Performance | 13 | No dedicated HRMS models | Add cycles, goals, ratings and increments. |
| 07 Compliance | 15 | EmployeeDocument | Version evidence, forms and policies. Isolate cases. |
| 08 Engagement | 8 | No dedicated HRMS models | Add budget versions, phasing and actuals. |
| 09 Exit | 10 | Employee status and leaving date | Add separation, clearance, settlement and letters. |
| 10 Reports | 5 | Operational records | Authorize queries, execution and exports. |

**147 specified + 10 inventory-only = 157 logical entries.** This includes built-ins and optional tables. Four of the 14 Core HR supporting records are already counted in 05 (bank and statutory) and 07 (documents and nominees). Common columns are a convention, not an additional table. No decision to create 157 physical tables is implied.

## Employee record

The existing minimum in [Employee](../backend/modules/hrms/models/employee.py) is employee code, first name, company and joining date. Status defaults to active and type to full time. Preserve existing API behavior during migration. Proposed requirements below apply at the named transition. Optional means nullable or blank according to the project type convention. Existing records can remain incomplete pending review.

| Target fields | Proposed requirement | Migration and validation |
|---|---|---|
| company_id, employee_code, first_name, date_of_joining | Required at creation | Allocate code transactionally with a unique constraint and retry. Preserve existing codes including 31–32 characters. Confirm format before generation. |
| user_id, middle_name, last_name | Optional at creation | Keep one user per linked employee. Login required for self-service. Add middle name and expand names from 80 to 100 without truncation. |
| branch_id, department_id, designation_id, grade_id, work_location_id | Propose required at HR verification for applicable assignments | Match company and tenant. Do not infer a branch from a city or a grade from a title. |
| employment_type_id, employee_status_id | Required after backfill | Seed codes including legacy part-time and active. HR must decide how active relates to confirmed and full-time to permanent. Keep unknowns for review. |
| reporting_manager_id | Conditional for reporting staff | Map reports_to. Reject self and cycles. Allow approved top-level exceptions. |
| official_email, official_phone | Optional until issued | Map work_email. Employee.phone is ambiguous, retain until classified. |
| probation_end_date, confirmation_date, notice_period_days, contract_end_date, last_working_date | Conditional by employment policy and transition | Nonnegative days. Validate date order. Confirm date_of_leaving semantics before mapping. |
| profile_photo, shift_id | Existing extensions | Photo already in model and migration 0003 in working tree. Keep private. Move shift changes to dated assignments with known start dates. |

## Proposed definitions for the ten pending supporting tables

These columns are design proposals. Each row inherits tenant, UUID and timestamps and requires employee_id. Use date for dates, integer for years, decimal for amounts and percentages, boolean for flags, text for notes, bounded strings for codes and labels. IDs reference protected tenant-compatible records except opaque PMG IDs. Optional columns are listed separately. Enforce a unique tenant/employee pair for one-to-one and a tenant/employee index for collections.

| Table | Required when row exists | Optional or conditional | Constraint or backfill |
|---|---|---|---|
| employee_personal_details | employee_id only at draft | date_of_birth, gender, personal_email, mobile, nationality, marital_status, blood_group, wedding_anniversary, hobbies, computer_proficiency, special_training, thesis_project, additional_info | One per employee. Move existing DOB, gender and personal email. Review applicability before collecting private fields. |
| employee_address | address_type, address_line1 | address_line2, city, state, postal_code, country, telephone, mobile, email | Unique per employee and type. Preserve free text as unclassified until confirmed present or permanent. |
| employee_family_details | relationship_id, full_name | occupation, date_of_birth, blood_group, lives_with_employee, town, state, dependent | Allow repeated relationships. Town and state conditional for ESI. |
| employee_emergency_contact | contact_name, phone | relationship_id, address, is_primary | At most one primary. Queue incomplete legacy name/phone pairs for correction. |
| employee_qualification | qualification_id, institute | specialization, institute_location, from_year, to_year, grade, percentage, document_id | Check ordered years and percentage 0–100. Link own certificates only. |
| employee_experience | organization, designation, from_date | location, to_date, annual_ctc, currency, proof_document_id | Ordered dates. Restrict compensation. Keep external experience separate from internal movement. |
| employee_skill | skill_id | proficiency, years_experience, verified_at, verified_by_id | Unique employee and skill. Nonnegative experience. |
| employee_project_assignment | project_id, effective_from | effective_to, allocation_percent, role_name | Validate via PMG interface. No overlap for same project and role. Confirm concurrent allocation cap. |
| employee_employment_history | effective_from, company_id, change_type | effective_to, branch_id, department_id, designation_id, grade_id, work_location_id, reporting_manager_id, reason, actor_id | Index employee and effective_from. Prevent overlapping primary assignments. Snapshot on transfer or promotion. |
| employee_status_history | status_id, effective_from | previous_status_id, reason, actor_id, source_event_id | Append transitions with unique event key when available. Derive end from next transition. |

For historical imports use a documented as-of date and import provenance. Never infer that today's manager, status or salary applied since joining. Keep previous unstructured data until reconciliation and retention review.

## Business document crosswalk

All names below are relative to [business-documents](sources/business-documents/). Page references use physical PDF pages. Scans were reviewed with local OCR. Treat extracted dates and table alignment as provisional. Workbook labels identify data owners. Formula validation, statutory applicability and policy sign-off remain release gates.

### Employee and joining forms

| Source | Field group | Destination and action |
|---|---|---|
| ASMEP Employee_Information_Form.pdf p1 | Name, number, manager, department, grade, designation, photograph | Employee and related masters. Reuse profile_photo. |
| p1 | Nationality, DOB, marital status, blood group, anniversary, PAN, Aadhaar | Personal details and encrypted statutory profile. PAN has a target. Aadhaar has no dedicated v1.4 column. Prefer a restricted reference if collection is approved. |
| p1 | Present and permanent addresses with telephone, mobile and email, emergency person, mobile and address | Two address rows and an emergency contact. Never copy one address into both without confirmation. |
| p1 | Relation, full name, occupation, DOB, blood group | Family rows with relationship lookup. Allow multiple children and siblings. |
| p2 | Course, degree, specialization, institute, location, from/to year, grade or percentage | Qualification rows with evidence. Sort most recent first. |
| p2 | Institute, program, location, dates, trainer | Proposed training rows with employee, provider, program, place, start/end and conducted_by. |
| p2 | Organization, location, title, annual CTC and duration | Experience rows. Restrict prior salary visibility. |
| p3 | Computer proficiency, special training, thesis/project, other information | Personal details plus skill links. Keep narrative distinct from verified proficiency. |
| p3 | Language and read/write/speak flags | Proposed employee language rows unique by employee and language. |
| p3 | Passport and driving licence numbers, issue/expiry, place/country | Private document plus proposed encrypted identity metadata per version. Use expiry checks. |
| p4 | Hobbies, conviction and illness responses/details, previous application and position | Hobbies optional. Match prior application via recruitment. Hold sensitive questions until purpose, access and retention approved. If approved use a restricted declaration with conditional details. |
| p4 | Non-relative reference name, address, designation, organization, phone, email | Proposed private reference rows linked to application or direct hire. Confirm consent and deletion policy. |
| p4 | Declaration, place, date and applicant signature | Store signed version with protected file, hash, signer and timestamp. Capture place separately in form payload. |
| p4 office use | Interview date, result, role, department, annual offer, joining date, remarks, signatory | Interview schedule and feedback, application decision, vacancy, candidate CTC and signed offer. HR-only writes. |
| List of documents - Joining formalities.pdf p1 | Items 1–6 cover age proof, address proof, Aadhaar details, PAN, bank evidence, academic certificates and marksheets | Seed separate checklist items. Accept indicated alternatives for age/address and cheque/passbook. Support multiple links per task where needed. |
| Same checklist | Items 7–10 cover latest payslip or salary certificate, prior relieving letter if employed, four passport photos, updated resume | Record original sighting for starred 7 and 8, count physical photos separately from profile image. Record employee and verifier identities, signatures and dates. Flag missing evidence for review. |
| EPF_Form 2.pdf pp1–2 | Member, parent/spouse, DOB, sex, marital status, account, addresses, EPF/EPS entry dates, dependent declarations | Prefill personal, family and statutory data. Snapshot scheme dates, declarations, signature, place, date and employer certificate in employee_statutory_form. |
| Same form | EPF share, nominee address, relationship, DOB, minor guardian, EPS family and nominee | Version nominee rows per scheme. Capture scheme-specific address and attestations in encrypted form. Validate share totals only for applicable schemes. |
| main_form-11-declaration-form-india.pdf p1 | Member and relative details, DOB, gender, marital status, contact, prior EPF/EPS flags, UAN, previous PF, exit date, certificate and PPO | Snapshot prior membership separately from current identifiers. Show section 9 for either prior membership, retaining optional certificate/PPO. |
| Same form | International worker, origin, passport validity, bank, IFSC, Aadhaar, PAN, undertaking and employer section | Conditionally request passport details. Reference verified KYC, retain signed version, capture employer confirmation separately. Never overwrite prior declarations. |
| ESI_FORM-1.pdf p1 (OCR) | Insurance number, employee and relative identity, sex, DOB, marital status, addresses, PIN, email, employer code/address, appointment and previous employer | Current statutory profile, employee, company and address plus encrypted form snapshot for previous insurance, employer and scheme fields. |
| Same form | Branch office, dispensary, nominee, family DOB, relation, co-residence, town/state, temporary card, photo, validity and signatures | Family and scheme nominee rows plus versioned signed ESI form. Keep dispensary and card details scheme-specific. |

Training, language, identity metadata, references, declarations and multi-document checklist links are extensions beyond the 157 entries. Review whether versioned form data suffices before adding any new physical table.

### Letters, policies and workbooks

| Source | Inputs and outputs | Destination and decision |
|---|---|---|
| Offer Letter.docx | Reference, date, recipient, role, location, reporting, proposed joining, annual CTC, notice and acceptance | Bind approved candidate_ctc version and vacancy snapshot to offer_letter. Preserve released and signed files. Remove example values before rendering. |
| Appointment Letter.docx | Identity, address, reference, designation, reporting, work site, joining, probation, pay, notice, termination and acceptance | Snapshot confirmed employee data and approved terms as private versioned employee_document. Define template version and signer. |
| ASMEP Working Timing & Attendance Policy V1 24Mar2026.pdf pp1–6 (OCR) | Office/branch vs site calendars, grade flex, breaks, approved locations, missed punches, regularization proof, late/early bands and exceptions | Shift, roster, weekly off, attendance_policy_master, employee_work_location_mapping, regularization and attendance_leave_impact. Review p1 April 1 vs FAQ February 1, 2026, frequency window, shared late/early counts, hours vs minutes precedence and EL/LOP edge cases. Early bands and multiple breaks may need extra configuration. |
| ASMEP - Code of Conduct Policy 24Mar2026.pdf pp15–22 (OCR) | Complaints, separation, settlement, signed acknowledgement | Policy version, assignment and evidence. Map notice/clearance to exit. General complaints need a separate routing decision. |
| ASMEP Posh Policy V1 23Mar2026.pdf pp1–5 (OCR) | Scope, reporting, confidentiality, manager responsibilities | Publish policy through ordinary acknowledgement. Restrict committee, assignment, cases, evidence and events to explicitly authorized participants. |
| CTC Calculator revised 24May2026 - Version 5 - 1213pm.xlsx (Sheet1, Sheet4) | Options, annual/monthly amounts, Basic + DA, HRA, conveyance, medical, flexi, gross, PT, PF, ESI | Map labels to component codes. Version structure calculations, rule sources and candidate snapshots. Finance must reconcile sample inputs, employer costs, rounding and both options before use. |
| Anand Payslip.pdf | Designation, days, LOP, bank, UAN, earnings, deductions, PF, ESI, gross and net pay | Mask identifiers, snapshot pay-period identity and component lines, reconcile payroll_entry before publishing payslip. Use synthetic test data. |
| ASMEP KRA & KPI Employee Performance Rating Form 1.xlsx (Appraisal Form, Rating Scale) | Employee, site, reviewer, cycle, KRA, KPI, target, weight and score | Snapshot goals, reviewer assignments, ratings and scale version. Validate total weight and score range. |
| ASMEP_Annual_Increment_Recommendation_Sheet.xlsx (Increment Sheet, Increment Policy) | Service eligibility, appraisal period, score, current CTC, increment percent, revised CTC and approval | Link review, increment policy and recommendation. Only approved amount creates a dated salary revision. |
| HR_Employee_Engagement_Annual_Budget_FY2027-28_updated.xlsx | Summary, Assumptions, Monthly Budget, Budget Detail, Festival Plan, Category Scope, Phasing, Engagement Calendar | Budget year/version, headcount and payroll assumptions, category, reserve, quantity, unit cost, frequency, month, event and expense. Reconcile monthly and annual totals. |
| Asmep- Brand Guidelines.pdf pp2–4 | Logo, #010073, #0dc74b, #ffffff, Squada One and Montserrat | Apply through shared UI and letter templates. Confirm approved legal entity name per company because sample headers differ. No employee column. |

## Mapping rules and exceptions

The matrix below compares 1,413 specification rows across 147 definitions with the local Django model registry, including auto-created Django joins. It expands slash-grouped names. **32 targets have a current model candidate and 115 have no direct counterpart.** New means a proposed capability to evaluate. A matching name is only a lexical match. Compare types, cardinality, scope and behavior before reuse. The DOCX remains the reference for proposed SQL types. See [HRMS models](../backend/modules/hrms/models/), [kernel](../backend/kernel/) and [PMG project](../backend/modules/pmg/models/project.py).

- Common master columns in v1.4 are id, is_active, created_at, updated_at, created_by_id and updated_by_id. BaseModel supplies UUID and timestamps. Add missing active flags and actor references where needed. TenantOwnedModel supplies tenant. Retain soft deletion and distinguish deactivation from deletion.
- Reuse User and built-in auth models. Resolve employee_id through Employee.user_id, never cast it to a user ID. Map AccessRole permissions and direct EmployeeAccess grants to reviewed role assignments. Do not turn unscoped group membership into business access. AuditLog already has entity references. Decide whether target_user_id needs an indexed projection.
- Company registration_number and tax_id are ambiguous. Confirm legal identifiers before copying. Preserve timezone, currency, country and weekly_off_days when extracting policy. Location has city/state/country, but a branch and a permitted work site can differ. Keep Designation.level until grade mapping is approved. Project.end_date needs expected vs actual classification.
- Applicant currently mixes person and application. Preserve full_name, notes, source, uploaded resume and employee link. Confirm expected_salary period before annualizing. Keep old posting requirements and opening dates. BiometricDevice represents a terminal. The proposed attendance_device represents a registered mobile device. Route historical device references through an explicit terminal link.
- Preserve Attendance.leave_request_id, source, reviewer notes, shift thresholds, optional holidays and legacy leave counters until dated rules and balances reconcile. A free-text reason needs classification. Review timestamps do not prove approval.
- SalaryStructure is currently per employee. Preserve basic as a component. Classify SalaryComponent.value by calc_type. Never infer annual CTC from basic alone. Retain published Payslip snapshots including period, total days and breakdown. Treat BankDetail.account_type and EmployeeDocument.uploaded_by as preserved extensions. Boolean verification lacks verifier and timestamp.
- Preserve current employee code uniqueness per tenant among nondeleted rows pending a decision on company-wise codes. Prefer additive schema changes and stable physical names over renaming existing Django tables for presentation.

## Table and field matrix


### RBAC (10)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `user_master` | User | id, username, password, email, first_name, last_name, is_active, is_staff, is_superuser, last_login, date_joined | — | — |
| `auth_group` | Group | id, name | — | — |
| `django_content_type` | ContentType | id, app_label, model | — | — |
| `auth_permission` | Permission | id, name, content_type_id, codename | — | — |
| `auth_group_permissions` | Group_permissions | id, group_id, permission_id | — | — |
| `user_role_assignment` | EmployeeAccess | id, created_at | employee_id → user_id, expires_at → valid_until | group_id, scope_type, company_id, branch_id, department_id, project_id, valid_from, is_active, assigned_by_id |
| `module_master` | New | — | — | id, module_code, module_name, is_active, sort_order |
| `menu_master` | New | — | — | id, module_id, parent_id, label, url_name, icon, sort_order, is_active |
| `menu_permission_mapping` | New | — | — | id, menu_id, permission_id |
| `access_audit_log` | AuditLog | id, actor_id, action | changes → details, created_at → occurred_at | target_user_id |

### Module 01 (14)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `company_master` | Company | email, phone | legal_name → company_name, name → display_name, address → registered_address | company_code, cin, gstin, pan, tan, website, logo, incorporation_date |
| `branch_master` | New | — | — | company_id, branch_code, branch_name, address, city, state, country, postal_code, email, phone, branch_head_id, is_head_office |
| `department_master` | Department | company_id | code → department_code, name → department_name, parent_id → parent_department_id, head_id → department_head_id | description |
| `designation_master` | Designation | — | name → designation_name | company_id, designation_code, description |
| `grade_master` | New | — | — | company_id, grade_code, grade_name, grade_level, description |
| `employment_type_master` | New | — | — | type_code, type_name, description |
| `employee_status_master` | New | — | — | status_code, status_name, description, is_terminal |
| `project_master` | Project | start_date, status, description | code → project_code, name → project_name | company_id, branch_id, client_name, project_manager_id, expected_end_date, actual_end_date |
| `work_location_master` | Location | company_id, address | name → location_name | branch_id, project_id, location_code, location_type, latitude, longitude, geofence_radius, geofence_enabled, timezone |
| `employee_master` | Employee | employee_code, user_id, company_id, department_id, designation_id, first_name, last_name, date_of_joining, probation_end_date | employment_type → employment_type_id, status → employee_status_id, location_id → work_location_id, reports_to_id → reporting_manager_id, work_email → official_email, date_of_leaving → last_working_date | branch_id, grade_id, middle_name, official_phone, confirmation_date, notice_period_days, contract_end_date |
| `document_type_master` | New | — | — | document_code, document_name, category, is_mandatory, requires_verification, requires_expiry_date, allowed_file_types, max_file_size_mb, description |
| `relationship_master` | New | — | — | relationship_code, relationship_name, description |
| `qualification_master` | New | — | — | qualification_code, qualification_name, qualification_level, description |
| `skill_master` | New | — | — | skill_code, skill_name, skill_category, description |

### Module 02 (22)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `vacancy_status_master` | New | — | — | status_code, status_name, description, display_order, is_terminal |
| `application_status_master` | New | — | — | status_code, status_name, description, display_order, is_terminal |
| `recruitment_source_master` | New | — | — | source_code, source_name, description |
| `interview_type_master` | New | — | — | type_code, type_name, description |
| `job_vacancy` | JobPosting | department_id, designation_id, hiring_manager_id | location_id → work_location_id, employment_type → employment_type_id, title → job_title, description → job_description, openings → number_of_openings, closes_on → application_deadline, status → status_id | vacancy_code, company_id, branch_id, grade_id, project_id, responsibilities, qualification_id, min_experience, max_experience, min_annual_ctc, max_annual_ctc, visibility, hiring_reason, requested_by_id, approved_by_id, approved_at, published_at, closed_at |
| `vacancy_skill_mapping` | New | — | — | vacancy_id, skill_id, is_mandatory, min_experience |
| `candidate_master` | Applicant | employee_id, email | phone → mobile_number | candidate_code, user_id, first_name, middle_name, last_name, date_of_birth, current_city, current_company, current_designation, total_experience, current_annual_ctc, expected_annual_ctc, notice_period_days, available_from, linkedin_url |
| `candidate_qualification` | New | — | — | candidate_id, qualification_id, specialization, institution_name, university_name, passing_year, score, score_type |
| `candidate_experience` | New | — | — | candidate_id, company_name, designation, start_date, end_date, is_current, responsibilities, reason_for_leaving |
| `candidate_document` | Applicant | — | resume → file_path | candidate_id, document_type_id, document_name, file_size, mime_type, version, verification_status, verified_by_id, verified_at, remarks |
| `job_application` | Applicant | — | job_id → vacancy_id, source → source_id, status → status_id | application_code, candidate_id, resume_document_id, referred_by_id, assigned_recruiter_id, application_date, expected_annual_ctc, screening_remarks, shortlisted_at, selected_at, rejection_reason |
| `application_status_history` | New | — | — | application_id, previous_status_id, new_status_id, changed_by_id, changed_at, remarks |
| `interview_round` | New | — | — | vacancy_id, interview_type_id, round_number, round_name, is_mandatory, passing_score, instructions |
| `interview_schedule` | New | — | — | application_id, interview_round_id, scheduled_start, scheduled_end, interview_mode, meeting_link, venue, scheduled_by_id, previous_schedule_id, status, remarks |
| `interview_panel` | New | — | — | interview_schedule_id, interviewer_id, is_panel_lead, feedback_required |
| `interview_feedback` | New | — | — | interview_panel_id, technical_rating, communication_rating, experience_rating, overall_rating, strengths, weaknesses, recommendation, remarks, submitted_at |
| `candidate_ctc` | New | — | — | application_id, version, current_annual_ctc, expected_annual_ctc, proposed_annual_ctc, approved_annual_ctc, salary_structure_id, calculation_snapshot, proposed_by_id, approved_by_id, approved_at, status, remarks |
| `offer_letter` | New | — | — | offer_code, application_id, candidate_ctc_id, version, offer_date, expected_joining_date, acceptance_deadline, offer_file_path, signed_offer_path, approved_by_id, released_at, accepted_at, declined_at, decline_reason, status |
| `background_verification` | New | — | — | application_id, verification_type, verification_agency, initiated_at, completed_at, verified_by_id, report_file_path, status, remarks |
| `onboarding_checklist_master` | New | — | — | checklist_code, checklist_name, category, document_type_id, responsible_role_id, employment_type_id, is_mandatory, requires_verification, due_days, display_order, description |
| `employee_onboarding` | New | — | — | onboarding_code, application_id, offer_letter_id, employee_id, assigned_hr_id, expected_joining_date, actual_joining_date, started_at, completed_at, status, remarks |
| `employee_onboarding_checklist` | New | — | — | onboarding_id, checklist_id, task_name, is_mandatory, assigned_to_id, employee_document_id, due_date, submitted_at, verified_by_id, verified_at, completed_at, status, remarks |

### Module 03 (19)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `shift_master` | Shift | start_time, end_time | name → shift_name | company_id, shift_code, break_minutes, working_minutes, is_night_shift, crosses_midnight, is_flexible, description |
| `attendance_policy_master` | New | — | — | company_id, policy_code, policy_name, version, late_grace_minutes, early_exit_grace_minutes, min_full_day_minutes, min_half_day_minutes, allowed_late_count, late_deduction_days, late_rule_bands, late_deduction_type, late_deduction_frequency, regularization_limit, regularization_allowed_days, geofence_required, selfie_required, device_binding_required, allow_offline_punch, overtime_allowed, min_overtime_minutes, max_gps_accuracy_meters, effective_from, effective_to, approved_by_id, approved_at |
| `attendance_status_master` | New | — | — | status_code, status_name, short_code, color_code, attendance_weight, description |
| `holiday_calendar_master` | New | — | — | company_id, calendar_code, calendar_name, calendar_year, description |
| `holiday_master` | Holiday | — | name → holiday_name, date → holiday_date | calendar_id, holiday_type, is_paid, description |
| `weekly_off_master` | New | — | — | company_id, weekly_off_code, weekly_off_name, off_day_rules, description |
| `regularization_reason_master` | New | — | — | reason_code, reason_name, requires_attachment, description |
| `employee_attendance_policy` | New | — | — | employee_id, attendance_policy_id, holiday_calendar_id, weekly_off_id, effective_from, effective_to, assigned_by_id, remarks |
| `employee_shift_assignment` | New | — | — | employee_id, shift_id, effective_from, effective_to, assigned_by_id, remarks |
| `employee_shift_roster` | New | — | — | employee_id, shift_id, roster_date, work_location_id, scheduled_start, scheduled_end, is_weekly_off, assigned_by_id, remarks |
| `employee_work_location_mapping` | New | — | — | employee_id, work_location_id, is_primary, effective_from, effective_to, assigned_by_id, remarks |
| `attendance_device` | New | — | — | employee_id, device_identifier, device_name, device_model, platform, os_version, app_version, registered_at, approved_by_id, approved_at, last_used_at, revoked_at, status |
| `attendance_punch_log` | AttendancePunch | id, employee_id, device_id | punched_at → punch_time, source → punch_source | punch_uuid, work_location_id, punch_type, device_time, server_received_at, latitude, longitude, gps_accuracy, distance_from_location, geofence_snapshot, geofence_status, selfie_path, ip_address, is_mock_location_detected, is_offline_punch, validation_status, rejection_reason, remarks |
| `employee_daily_attendance` | Attendance | employee_id, is_late, is_regularized | date → attendance_date, check_in → actual_in, check_out → actual_out, work_minutes → total_working_minutes, status → attendance_status_id, notes → remarks | shift_id, attendance_policy_id, roster_id, scheduled_in, scheduled_out, first_punch_id, last_punch_id, total_punches, break_minutes, late_minutes, early_exit_minutes, overtime_minutes, is_early_exit, is_missing_punch, is_holiday, is_weekly_off, attendance_days, calculation_version, calculated_at |
| `attendance_regularization` | AttendanceRegularization | employee_id, status | date → attendance_date, requested_check_in → requested_in, requested_check_out → requested_out, reason → employee_remarks | request_code, daily_attendance_id, reason_id, original_in, original_out, requested_status_id, original_snapshot, attachment_path, applied_at, current_approver_id, approved_by_id, approved_at, rejection_reason |
| `regularization_approval_history` | New | — | — | id, regularization_id, approval_level, action_by_id, previous_status, new_status, action, action_at, remarks |
| `attendance_overtime` | New | — | — | employee_id, daily_attendance_id, overtime_date, calculated_minutes, requested_minutes, approved_minutes, compensation_type, reason, requested_at, approved_by_id, approved_at, status, remarks |
| `monthly_attendance_summary` | New | — | — | employee_id, period_id, attendance_year, attendance_month, total_calendar_days, eligible_calendar_days, total_working_days, present_days, absent_days, half_days, weekly_off_days, holiday_days, paid_leave_days, unpaid_leave_days, late_count, early_exit_count, missing_punch_count, regularization_count, total_working_minutes, approved_overtime_minutes, el_deduction_days, lop_days, payable_days, calculation_version, calculated_at, status, remarks |
| `attendance_period_lock` | New | — | — | company_id, period_code, attendance_year, attendance_month, period_start, period_end, status, locked_by_id, locked_at, unlocked_by_id, unlocked_at, unlock_reason, is_payroll_processed, remarks |

### Module 04 (13)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `leave_type_master` | LeaveType | is_paid | code → leave_code, name → leave_name | company_id, requires_balance, description |
| `leave_period_master` | New | — | — | company_id, period_code, period_name, start_date, end_date, status, closed_by_id, closed_at |
| `leave_policy_master` | New | — | — | company_id, policy_code, policy_name, version, effective_from, effective_to, status, approved_by_id, approved_at, description |
| `leave_policy_rule` | New | — | — | leave_policy_id, leave_type_id, annual_entitlement, accrual_frequency, prorate_on_joining, prorate_on_exit, min_service_days, probation_allowed, probation_monthly_limit, allow_half_day, min_request_days, max_consecutive_days, notice_days, allow_backdated, max_backdated_days, exclude_holidays, exclude_weekly_off, requires_attachment, attachment_after_days, carry_forward_allowed, max_carry_forward_days, carry_expiry_days, encashment_allowed, allow_negative_balance, max_negative_days, insufficient_balance_action, remarks |
| `employee_leave_policy` | New | — | — | employee_id, leave_policy_id, effective_from, effective_to, assigned_by_id, remarks |
| `employee_leave_balance` | LeaveBalance | employee_id, leave_type_id | pending → reserved_days | leave_period_id, available_days, posted_balance_days, last_transaction_at, as_of_date, version, remarks |
| `leave_application` | LeaveRequest | employee_id, leave_type_id, reason, status | start_date → from_date, end_date → to_date, days → total_requested_days | application_code, leave_policy_id, attachment_path, applied_at, current_approver_id, approved_by_id, approved_at, rejection_reason, cancelled_at, remarks |
| `leave_application_day` | New | — | — | application_id, leave_date, leave_period_id, day_part, requested_days, chargeable_days, paid_days, unpaid_days, is_holiday, is_weekly_off, status, policy_rule_id, remarks |
| `leave_approval_history` | New | — | — | id, application_id, approval_level, action_by_id, previous_status, new_status, action, action_at, remarks |
| `leave_transaction_ledger` | New | — | — | id, balance_id, transaction_uuid, transaction_type, effective_date, posted_days_delta, reserved_days_delta, application_day_id, daily_attendance_id, adjustment_id, reversal_of_id, source_key, posted_by_id, posted_at, remarks |
| `leave_balance_adjustment` | New | — | — | adjustment_code, balance_id, adjustment_type, requested_days_delta, approved_days_delta, effective_date, reason, evidence_path, requested_by_id, approved_by_id, approved_at, status, remarks |
| `attendance_leave_impact` | New | — | — | employee_id, daily_attendance_id, leave_type_id, leave_application_day_id, attendance_policy_id, impact_date, impact_type, impact_reason, requested_days, approved_days, ledger_transaction_id, status, source_key, supersedes_id, approved_by_id, approved_at, remarks |
| `leave_period_processing` | New | — | — | company_id, leave_period_id, processing_type, effective_date, run_code, status, initiated_by_id, started_at, completed_at, result_summary, remarks |

### Module 05 (18)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `salary_component_master` | SalaryComponent | — | name → component_name, kind → component_type | company_id, component_code, is_ctc_component, is_cash_component, is_taxable, is_statutory, display_order, description |
| `salary_structure_master` | New | — | — | company_id, structure_code, structure_name, version, currency, effective_from, effective_to, status, approved_by_id, approved_at, description |
| `salary_structure_component` | SalaryComponent | — | calc_type → calculation_type | salary_structure_id, component_id, base_component_id, fixed_amount, percentage, formula_config, min_amount, max_amount, calculation_order, rounding_scale, remarks |
| `employee_salary` | SalaryStructure | employee_id, effective_from | — | salary_structure_id, revision_no, candidate_ctc_id, previous_salary_id, annual_ctc, annual_gross, effective_to, revision_reason, status, approved_by_id, approved_at, remarks |
| `employee_salary_component` | New | — | — | employee_salary_id, component_id, monthly_amount, annual_amount, calculation_snapshot, is_override, remarks |
| `statutory_rule_master` | New | — | — | company_id, rule_code, rule_name, rule_type, jurisdiction, version, effective_from, effective_to, rule_config, source_reference, status, approved_by_id, approved_at |
| `employee_bank_details` | BankDetail | employee_id, account_holder_name, bank_name, ifsc_code | branch → branch_name, account_number → account_number_ciphertext | account_number_last4, is_primary, effective_from, effective_to, verification_status, verified_by_id, verified_at |
| `employee_statutory_details` | New | — | — | employee_id, uan_ciphertext, pf_member_id_ciphertext, esi_insurance_no_ciphertext, pan_ciphertext, pf_applicable, esi_applicable, pt_jurisdiction, tax_regime_code, verification_status, verified_by_id, verified_at |
| `payroll_period` | New | — | — | company_id, attendance_period_id, period_code, period_start, period_end, payment_date, status, locked_by_id, locked_at |
| `payroll_run` | New | — | — | payroll_period_id, run_code, run_type, version, status, calculation_snapshot, initiated_by_id, started_at, completed_at, approved_by_id, approved_at, remarks |
| `payroll_entry` | Payslip | employee_id, lop_days, gross_earnings, total_deductions, net_pay, status | paid_days → payable_days | payroll_run_id, employee_salary_id, attendance_summary_id, input_snapshot, employer_contribution, currency, remarks |
| `payroll_entry_component` | New | — | — | payroll_entry_id, component_id, statutory_rule_id, amount, quantity, calculation_snapshot, description |
| `payroll_adjustment` | New | — | — | employee_id, target_period_id, original_entry_id, component_id, adjustment_code, amount_delta, source_key, reason, status, approved_by_id, approved_at, posted_entry_id |
| `employee_tax_declaration` | New | — | — | employee_id, financial_year, version, regime_code, declared_details, evidence_path, status, submitted_at, verified_by_id, verified_at |
| `payslip` | Payslip | published_at, status | — | payroll_entry_id, payslip_code, version, file_path, file_hash, generated_at |
| `payroll_payment_batch` | New | — | — | payroll_run_id, batch_code, payment_mode, total_amount, file_path, status, approved_by_id, approved_at, submitted_at |
| `payroll_payment` | New | — | — | batch_id, payroll_entry_id, bank_detail_id, amount, payment_reference, idempotency_key, payment_date, status, failure_reason, reconciled_at |
| `payroll_approval_history` | New | — | — | id, payroll_run_id, action_by_id, action, previous_status, new_status, action_at, remarks |

### Module 06 (13)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `appraisal_cycle_master` | New | — | — | company_id, cycle_code, cycle_name, period_start, period_end, submission_deadline, review_deadline, status, remarks |
| `kra_master` | New | — | — | company_id, department_id, kra_code, kra_name, description |
| `kpi_master` | New | — | — | kra_id, kpi_code, kpi_name, measurement_unit, measurement_direction, description |
| `rating_scale_master` | New | — | — | company_id, scale_code, scale_name, version, min_score, max_score, effective_from, effective_to, status, approved_by_id |
| `rating_scale_band` | New | — | — | rating_scale_id, band_code, band_name, min_score, max_score, is_upper_inclusive, display_order, description |
| `employee_performance_plan` | New | — | — | employee_id, appraisal_cycle_id, rating_scale_id, plan_version, status, approved_by_id, approved_at, remarks |
| `employee_performance_goal` | New | — | — | performance_plan_id, kra_id, kpi_id, goal_description, target_value, target_text, weight_percentage, due_date, actual_value, achievement_text, evidence_path |
| `performance_review` | New | — | — | performance_plan_id, review_version, self_score, manager_score, final_score, rating_band_id, achievements, development_needs, hr_comments, status, finalized_by_id, finalized_at |
| `performance_reviewer` | New | — | — | review_id, reviewer_user_id, reviewer_type, reviewer_order, is_required, status, submitted_at, comments |
| `performance_goal_rating` | New | — | — | performance_reviewer_id, performance_goal_id, score, comments, submitted_at |
| `increment_policy_master` | New | — | — | company_id, policy_code, version, rating_scale_id, min_service_months, rule_config, effective_from, effective_to, status, approved_by_id, approved_at |
| `increment_recommendation` | New | — | — | review_id, increment_policy_id, current_salary_id, current_ctc, recommended_percent, manager_percent, approved_percent, new_ctc, effective_date, new_salary_id, status, approved_by_id, approved_at, remarks |
| `performance_approval_history` | New | — | — | id, review_id, increment_id, action_by_id, action, previous_status, new_status, action_at, remarks |

### Module 07 (15)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `policy_master` | New | — | — | company_id, policy_code, policy_name, category, description |
| `policy_version` | New | — | — | policy_id, version_no, effective_from, effective_to, document_path, document_hash, acknowledgement_required, status, approved_by_id, approved_at, published_at |
| `policy_assignment` | New | — | — | policy_version_id, employee_id, assigned_at, due_date, assigned_by_id, status, remarks |
| `policy_acknowledgement` | New | — | — | policy_assignment_id, acknowledged_by_id, acknowledged_at, acknowledgement_method, document_hash, evidence_path |
| `employee_document` | EmployeeDocument | employee_id, expiry_date | doc_type → document_type_id, title → document_name, file → file_path, is_verified → verification_status | version, file_hash, file_size, mime_type, verified_by_id, verified_at, remarks |
| `employee_nominee` | New | — | — | employee_id, relationship_id, scheme_code, nominee_name_ciphertext, date_of_birth, share_percent, guardian_details_ciphertext, effective_from, effective_to, verification_status |
| `statutory_form_master` | New | — | — | form_code, form_name, scheme_code, version, template_path, field_schema, effective_from, effective_to, description |
| `employee_statutory_form` | New | — | — | employee_id, form_master_id, form_version, form_data_ciphertext, generated_document_id, status, submitted_at, verified_by_id, verified_at, signed_at, remarks |
| `compliance_submission` | New | — | — | employee_form_id, submission_type, submitted_by_id, submitted_at, external_reference, status, receipt_path, remarks |
| `posh_committee` | New | — | — | company_id, committee_code, committee_name, jurisdiction, effective_from, effective_to, status |
| `posh_committee_member` | New | — | — | committee_id, user_id, external_contact_ciphertext, member_role, effective_from, effective_to, status |
| `posh_case` | New | — | — | case_code, committee_id, complainant_user_id, respondent_employee_id, intake_details_ciphertext, received_at, status, closed_at, retention_until |
| `posh_case_assignment` | New | — | — | case_id, committee_member_id, access_role, assigned_by_id, assigned_at, revoked_at |
| `posh_case_event` | New | — | — | id, case_id, actor_id, event_type, event_at, event_details_ciphertext, next_due_date |
| `posh_case_document` | New | — | — | case_id, document_label_ciphertext, file_path, file_hash, uploaded_by_id, uploaded_at, visibility_scope |

### Module 08 (8)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `engagement_category_master` | New | — | — | company_id, category_code, category_name, description |
| `engagement_budget` | New | — | — | company_id, financial_year, budget_code, version, planned_headcount, annual_payroll_ctc, contingency_percent, approved_total, status, approved_by_id, approved_at |
| `engagement_budget_line` | New | — | — | budget_id, category_id, initiative_name, cost_basis, quantity, unit_cost, frequency, annual_planned_amount, remarks |
| `engagement_budget_phasing` | New | — | — | budget_line_id, allocation_month, planned_amount, remarks |
| `engagement_event` | New | — | — | company_id, category_id, budget_line_id, event_code, event_name, description, start_at, end_at, location, organizer_id, expected_participants, status |
| `engagement_event_participant` | New | — | — | event_id, employee_id, registration_status, registered_at, attendance_status, feedback_score, feedback |
| `engagement_expense` | New | — | — | event_id, budget_line_id, expense_code, expense_date, vendor_name, amount, approved_amount, invoice_reference, evidence_path, status, approved_by_id, approved_at, payment_reference, remarks |
| `engagement_approval_history` | New | — | — | id, budget_id, expense_id, actor_id, action, action_at, remarks |

### Module 09 (10)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `separation_reason_master` | New | — | — | company_id, reason_code, reason_name, separation_type, description |
| `employee_resignation` | New | — | — | employee_id, request_code, reason_id, requested_at, notice_start_date, notice_period_days, expected_last_working_date, requested_last_working_date, approved_last_working_date, notice_waiver_days, reason_text, status, approved_by_id, approved_at, remarks |
| `exit_checklist_master` | New | — | — | company_id, checklist_code, checklist_name, category, responsible_role_id, is_mandatory, due_days, description |
| `employee_exit_checklist` | New | — | — | resignation_id, checklist_id, task_name, is_mandatory, assigned_to_id, due_date, evidence_path, status, cleared_by_id, cleared_at, remarks |
| `exit_handover` | New | — | — | resignation_id, project_id, handover_to_id, handover_item, description, evidence_path, status, accepted_by_id, accepted_at |
| `exit_clearance` | New | — | — | resignation_id, department_id, clearance_type, outstanding_amount, status, cleared_by_id, cleared_at, remarks |
| `exit_approval_history` | New | — | — | id, resignation_id, action_by_id, action, previous_status, new_status, action_at, remarks |
| `final_settlement` | New | — | — | resignation_id, settlement_code, version, payroll_period_id, last_working_date, gross_payable, total_recovery, net_settlement, calculation_snapshot, status, approved_by_id, approved_at, payroll_entry_id, remarks |
| `final_settlement_component` | New | — | — | settlement_id, component_id, source_type, source_reference, quantity, amount, direction, calculation_snapshot |
| `exit_document` | New | — | — | resignation_id, employee_document_id, document_type_id, version, issued_by_id, issued_at, status |

### Module 10 (5)

| Target | Current model | Matching names | Proposed mapping from current to target | Missing or separate design |
|---|---|---|---|---|
| `report_master` | New | — | — | report_code, report_name, module_code, description, report_handler, allowed_formats, filter_schema, sensitivity |
| `report_permission_mapping` | New | — | — | report_id, permission_id, allow_export |
| `report_saved_filter` | New | — | — | report_id, user_id, filter_name, filter_config, is_default |
| `report_execution` | New | — | — | report_id, requested_by_id, request_uuid, parameter_snapshot, scope_snapshot, as_of_at, output_format, status, requested_at, started_at, completed_at, row_count, result_path, expires_at, error_summary |
| `report_export_audit` | New | — | — | id, report_execution_id, report_id, actor_id, action, action_at, scope_snapshot, format |
