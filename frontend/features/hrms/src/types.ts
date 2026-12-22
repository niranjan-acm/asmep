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
export interface Job {
  id: string;
  title: string;
  openings: number;
  status: string;
  description: string;
  department: string | null;
  employment_type: string;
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
