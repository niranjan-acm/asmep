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
  break_minutes: number;
  early_minutes: number;
  overtime_minutes: number;
  approved_overtime: number;
  work_mode: string;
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
    reimbursement?: string;
    outside_employment?: number;
    employer?: { name: string; amount: string }[];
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

export interface JobApplication {
  id: string;
  full_name: string;
  email: string;
  job: string;
  title: string;
  company: string | null;
  status: string;
  held_from: string;
  created_at: string;
  source: string;
}

export interface InterviewOptions {
  types: Named[];
  people: (Named & { company: string })[];
}

export interface PanelFeedback {
  technical: number;
  communication: number;
  experience: number;
  problem_solving: number;
  overall: number;
  recommendation: string;
  remarks: string;
}

export interface PanelSlot {
  id: string;
  candidate: string;
  title: string;
  type_name: string;
  number: number;
  revision: number;
  starts_at: string;
  ends_at: string;
  mode: string;
  venue: string;
  instructions: string;
  contact: string;
  status: string;
  panel: (Named & { feedback: PanelFeedback | null })[];
}

export interface InterviewSlot extends PanelSlot {
  application: string;
  company: string;
  coordinator: string;
  kind: string;
  invitations: { attempt: number; status: string; message: string }[];
}

export interface ApplicationEvent {
  id: string;
  stage: string;
  event: string;
  actor_id: string;
  created_at: string;
  reason: string;
}

export type CTCVersion = import("./schemas/ctc").CTCForm & {
  id: string;
  version: number;
  status: "draft" | "active" | "inactive";
};

export interface CTCSetup {
  companies: Named[];
  locations: (Named & { company: string })[];
  versions: CTCVersion[];
}

export interface CTCBaseline {
  current: string | null;
  expected: string | null;
}

export interface CTCSnapshot extends CTCBaseline {
  application: string;
  configuration: string;
  version: number;
  inputs: import("./schemas/ctc").CTCInputs;
  monthly: Record<string, string>;
  annual: Record<string, string>;
  hike_percent: string | null;
  tax_source: "manual" | "location";
}

export interface InvitationInfo {
  status: string; email: string; expires_at: string | null; accepted_at: string | null;
  enabled: boolean; preview: boolean; history: { event: string; created_at: string }[];
}

export interface PortalProfile {
  name: string; code: string; company: string; position: string; joining: string;
  login: string; expires_at: string;
}

export interface OnboardingRow {
  id: string; application: string; employee: string; name: string; code: string;
  company: string; position: string; expected_joining: string; status: string;
  offer: string; annual: string | null; revision: number;
}

export interface OnboardingPreview {
  application: string; offer: string; name: string; email: string; code: string;
  company: string; branch: string; department: string; designation: string; grade: string;
  employment: string; annual: string | null; joining: string;
  managers: { id: string; name: string }[];
}

export interface OfferLetter {
  id: string;
  application: string;
  version: number;
  revision: number;
  reference: string;
  status: string;
  snapshot: { candidate: string; company: string; designation: string; email: string; annual: string;
    ctc_revision: number; manager: string; address: string; location: string; department: string; introduction: string };
  offer_date: string;
  deadline: string;
  joining: string;
  verified: boolean;
  events: { event: string; reason: string; at: string }[];
}

export interface CTCProposal {
  id: string;
  revision: number;
  created_at: string;
  finalized_at: string | null;
  snapshot: CTCSnapshot;
}

export interface CTCWorkspace extends CTCBaseline {
  version: number | null;
  automatic_pt: boolean;
  history: CTCProposal[];
}

export type ProfileRows = Record<string, Record<string, string>[]>;
export interface ProfileForm {
  data: ProfileRows;
  revision: number;
  masked: string[];
  required_identity: string[];
  choices: Record<string, [string, string][]>;
  previous_address: string;
  locked: boolean;
  correction: string;
}
export interface ProfileProgress {
  stage?: string;
  outstanding?: number;
  corrections?: Record<string,string>;
  states: Record<string, { status: string; revision: number; saved: string }>;
  total: number;
  completed: number;
  percent: number;
  code: string;
  email: string;
  company: string;
  joining: string;
  position: string;
}
