export type EmployeeImportMode = "create" | "update" | "upsert" | "validate";

export interface EmployeeImportIssue {
  row_number: number;
  field: string;
  code: string;
  message: string;
}

export interface EmployeeImportPreview {
  batch_id: string;
  batch_number: string;
  batch_status: string;
  mode: EmployeeImportMode;
  can_confirm: boolean;
  summary: {
    total_rows: number;
    valid_rows: number;
    invalid_rows: number;
    proposed_creates: number;
    proposed_updates: number;
    skipped_rows: number;
    total_errors: number;
    total_warnings: number;
  };
  rows: {
    row_number: number;
    status: "valid" | "invalid";
    action: "create" | "update" | "skip" | null;
  }[];
  errors: EmployeeImportIssue[];
  warnings: EmployeeImportIssue[];
}

export interface ImportCounts {
  total: number;
  created: number;
  updated: number;
  skipped: number;
  failed: number;
}

export interface ImportOutcome extends ImportCounts {
  batch_id: string;
  status: "completed" | "failed";
  error_code: string | null;
}

export interface ImportBatch extends ImportCounts {
  id: string;
  batch_number: string;
  company_id: string;
  mode: EmployeeImportMode;
  status: string;
  created_at: string;
  completed_at: string | null;
  valid: number;
  invalid: number;
  warning_rows: number;
}

export interface ImportDetail {
  batch: ImportBatch;
  failure: { code: string; message: string } | null;
  rows: Page<{ row_number: number; action: string | null; status: string }>;
}

export interface Page<T> {
  count: number;
  results: T[];
}

export interface Employee {
  profile_status: string;
  profile_can_edit: boolean;
  id: string;
  employee_code: string;
  first_name: string;
  last_name: string;
  full_name: string;
  work_email: string;
  phone: string;
  personal_email?: string;
  address?: string;
  profile_photo?: string | null;
  date_of_birth?: string | null;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  company: string;
  department: string | null;
  designation: string | null;
  location: string | null;
  shift: string | null;
  reports_to: string | null;
  department_name: string | null;
  designation_name: string | null;
  manager_name: string | null;
  employment_type: string;
  status: string;
  date_of_joining: string;
  date_of_leaving: string | null;
  username?: string | null;
  role: string | null;
  user: string | null;
}
export interface Named {
  id: string;
  name: string;
}
export interface Company extends Named {
  currency: string;
  timezone: string;
}
export interface LeaveType extends Named {
  code: string;
  annual_quota: string;
  is_paid: boolean;
  allow_half_day: boolean;
  is_active: boolean;
}
export interface LeaveBalance {
  id: string;
  employee: string;
  leave_type: string;
  leave_type_name: string;
  year: number;
  allocated: string;
  carried_forward: string;
  used: string;
  pending: string;
  available: string;
}
export interface LeaveRequest {
  id: string;
  employee: string;
  employee_name: string;
  leave_type: string;
  leave_type_name: string;
  start_date: string;
  end_date: string;
  is_half_day: boolean;
  days: string;
  reason: string;
  status: string;
  decision_note: string;
}
export interface Attendance {
  id: string;
  employee: string;
  employee_code: string;
  employee_name: string;
  date: string;
  check_in: string | null;
  check_out: string | null;
  work_minutes: number;
  status: string;
  is_late: boolean;
  source: string;
  is_regularized: boolean;
  notes: string;
}
export interface Regularization {
  id: string;
  employee: string;
  employee_name: string;
  date: string;
  requested_check_in: string;
  requested_check_out: string;
  reason: string;
  status: string;
  review_note: string;
}
export interface Payslip {
  id: string;
  employee: string;
  employee_code: string;
  employee_name: string;
  period_year: number;
  period_month: number;
  total_days: number;
  paid_days: string;
  lop_days: string;
  gross_earnings: string;
  total_deductions: string;
  net_pay: string;
  status: string;
  breakdown: {
    earnings: { name: string; amount: string }[];
    deductions: { name: string; amount: string }[];
  };
}
export type VacancyChoice = Named & { company?: string | null; branch?: string | null; code?: string };
export type VacancyOptions = Record<string, VacancyChoice[]>;
export interface VacancyEvent {
  created_at: string;
  actor: string;
  action: string;
  fields: string[];
}

export interface Job {
  id: string;
  vacancy_code: string | null;
  title: string;
  openings: number;
  filled?: number;
  remaining?: number;
  status: "open" | "closed" | "draft";
  visibility?: "internal" | "external" | "both";
  description: string;
  responsibilities: string;
  requirements: string;
  department: string | null;
  company?: string | null;
  branch?: string | null;
  designation?: string | null;
  hiring_manager?: string | null;
  grade?: string | null;
  location: string | null;
  qualification?: string | null;
  skill_ids?: string[];
  employment_type: string;
  employment_type_master?: string | null;
  min_experience?: string | null;
  max_experience?: string | null;
  min_annual_ctc?: string | null;
  max_annual_ctc?: string | null;
  opened_at?: string | null;
  closes_on: string | null;
  closed_at?: string | null;
}
export interface Applicant {
  id: string;
  job: string;
  full_name: string;
  email: string;
  phone: string;
  status: string;
  source: string;
  employee: string | null;
}
export interface Device {
  id: string;
  name: string;
  serial_number: string;
  is_active: boolean;
  last_seen_at: string | null;
}

export type CandidateSummary = {
  id: string; first_name: string; middle_name: string; last_name: string;
  email: string; phone: string; current_company: string; submitted: boolean;
};
export type CandidateEducation = { qualification: string; institute: string; passing_year: number | null };
export type CandidateExperience = {
  employer: string; position: string; started_on: string | null; ended_on: string | null;
};
export type ResumeVersion = { id: string; version: number; extension: string; created_at: string };
export type CandidateDetail = CandidateSummary & {
  revision: number; draft_job: string | null; source: string | null;
  skills: string[]; languages: string[]; education: CandidateEducation[]; experience: CandidateExperience[];
  resumes: ResumeVersion[];
  applications: { id: string; job_id: string; job__title: string; status: string; resume_version_id: string | null }[];
};
export type ResumePreview = {
  fields: Record<string, string | string[]>; preview: string; warnings: string[]; missing: string[];
};
