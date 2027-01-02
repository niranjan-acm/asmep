import { byCode } from "./masters";
import type { PortalModule } from "./modules.config";
import type { Selection } from "../components/SidebarMenu";

// Only link to screens implemented by the feature packages.
const destinations: Record<string, Record<string, string>> = {
  HRMS: {
    "Company Master": "/hrms/companies",
    Departments: "/hrms/settings",
    Designations: "/hrms/settings",
    Branches: "/hrms/settings",
    Shifts: "/hrms/shifts",
    "Employee Master": "/hrms/employees",
    "Vacancy Management": "/hrms/vacancies",
    "Job Applications": "/hrms/job-applications",
    "Interview Schedule": "/hrms/interviews",
    "My Interviews": "/hrms/my-interviews",
    "Selected Candidates": "/hrms/selected-candidates",
    "Offers": "/hrms/offers",
    "Pre-Onboarding": "/hrms/pre-onboarding",
    "Joining Forms": "/hrms/joining-forms",
    "Document Verification": "/hrms/document-verification",
    "Joining Confirmation": "/hrms/joining-confirmation",
    "Appointment Letters": "/hrms/appointment-letters",
    "Employee Activation": "/hrms/employee-activation",
    "CTC Calculation": "/hrms/ctc-calculation",
    "CTC Configuration": "/hrms/ctc-configuration",
    Candidates: "/hrms/recruitment",
    "Attendance Dashboard": "/hrms/attendance-management",
    "My Attendance": "/hrms/attendance",
    "Mobile Punch": "/hrms/mobile-punch",
    "Team Attendance": "/hrms/team-attendance",
    "Attendance Register": "/hrms/attendance-register",
    "Manual Attendance": "/hrms/manual-attendance",
    "Attendance Policy": "/hrms/attendance-policy",
    "Regularization": "/hrms/regularization",
    "Regularization Approval": "/hrms/regularization-approval",
    "Late Coming": "/hrms/late-coming",
    "Missing Punch": "/hrms/missing-punch",
    "Overtime Management": "/hrms/overtime-management",
    "Biometric Devices": "/hrms/biometric-devices",
    "Attendance Import": "/hrms/attendance-import",
    "Monthly Finalization": "/hrms/monthly-finalization",
    "Attendance Reports": "/hrms/attendance-reports",
    "Leave Dashboard": "/hrms/leave-dashboard",
    "My Leave": "/hrms/leave",
    "Applications": "/hrms/leave-application",
    "Leave Balance": "/hrms/leave-balance",
    "Leave History": "/hrms/leave-history",
    "Leave Calendar": "/hrms/leave-calendar",
    "Team Leave": "/hrms/team-leave",
    "Approvals": "/hrms/leave-approvals",
    "Leave Cancellation": "/hrms/leave-cancellation",
    "Leave Type Master": "/hrms/leave-type-master",
    "Leave Policy": "/hrms/leave-policy",
    "Leave Allocation": "/hrms/leave-allocation",
    "Leave Adjustment": "/hrms/leave-adjustment",
    "Leave Ledger": "/hrms/leave-ledger",
    "Compensatory Off": "/hrms/compensatory-off",
    "Leave Encashment": "/hrms/leave-encashment",
    "Holiday Calendar": "/hrms/holiday-calendar",
    "EL Deductions": "/hrms/el-deductions",
    "LOP": "/hrms/lop",
    "Leave Year Closing": "/hrms/leave-year-closing",
    "Leave Reports": "/hrms/leave-reports",
    Payslips: "/hrms/payslips",
    "Salary Component Master": "/hrms/salary-component-master",
    "Salary Structure Template": "/hrms/salary-structure-template",
    "Payroll Policy": "/hrms/payroll-policy",
    "Payroll Calendar": "/hrms/payroll-calendar",
    "Statutory Configuration": "/hrms/statutory-configuration",
    "Tax Configuration": "/hrms/tax-configuration",
    "Overtime Rate Master": "/hrms/overtime-rate-master",
    "Deduction Rules": "/hrms/deduction-rules",
    "Loan & Advance Type": "/hrms/loan-advance-type",
    "Reimbursement Category": "/hrms/reimbursement-category",
    "Bonus & Incentive Type": "/hrms/bonus-incentive-type",
    "Bank Payment Configuration": "/hrms/bank-payment-configuration",
    "Policy Category Master": "/hrms/policy-category-master",
    "Policy Type Master": "/hrms/policy-type-master",
    "Compliance Category Master": "/hrms/compliance-category-master",
    "Compliance Type Master": "/hrms/compliance-type-master",
    "Compliance Frequency Master": "/hrms/compliance-frequency-master",
    "Statutory Form Master": "/hrms/statutory-form-master",
    "Grievance Category Master": "/hrms/grievance-category-master",
    "Disciplinary Action Master": "/hrms/disciplinary-action-master",
    "Committee Master": "/hrms/committee-master",
    "Notice Template Master": "/hrms/notice-template-master",
    "Engagement Category Master": "/hrms/engagement-category-master",
    "Event Type Master": "/hrms/event-type-master",
    "Expense Category Master": "/hrms/expense-category-master",
    "Reward & Recognition Master": "/hrms/reward-recognition-master",
    "Engagement Policy": "/hrms/engagement-policy",
    "Engagement Dashboard": "/hrms/engagement-dashboard",
    "Annual Budgets": "/hrms/annual-budgets",
    "Monthly Budget Allocation": "/hrms/monthly-budget-allocation",
    "Budget Approval": "/hrms/budget-approval",
    "Budget Revision": "/hrms/budget-revision",
    "Events": "/hrms/events",
    "Engagement Calendar": "/hrms/engagement-calendar",
    "Festival Planning": "/hrms/festival-planning",
    "Event Registration": "/hrms/event-registration",
    "Event Attendance": "/hrms/event-attendance",
    "Event Feedback": "/hrms/event-feedback",
    "Expenses": "/hrms/expenses",
    "Expense Approval": "/hrms/expense-approval",
    "Budget vs Actual": "/hrms/budget-vs-actual",
    "Announcements & Circulars": "/hrms/announcements-circulars",
    "Birthdays & Work Anniversaries": "/hrms/birthdays-work-anniversaries",
    "Rewards & Recognition": "/hrms/rewards-recognition",
    "Employee Appreciation": "/hrms/employee-appreciation",
    "Surveys & Polls": "/hrms/surveys-polls",
    "Suggestion Box": "/hrms/suggestion-box",
    "Employee Welfare": "/hrms/employee-welfare",
    "Engagement Reports": "/hrms/engagement-reports",
    "Separation Type Master": "/hrms/separation-type-master",
    "Separation Reason Master": "/hrms/separation-reason-master",
    "Notice Period Policy": "/hrms/notice-period-policy",
    "Exit Checklist Master": "/hrms/exit-checklist-master",
    "Clearance Department Master": "/hrms/clearance-department-master",
    "Exit Interview Questionnaire": "/hrms/exit-interview-questionnaire",
    "F&F Settlement Policy": "/hrms/ff-settlement-policy",
    "Gratuity Configuration": "/hrms/gratuity-configuration",
    "Exit Document Template": "/hrms/exit-document-template",
    "Exit Dashboard": "/hrms/exit-dashboard",
    "Resignation": "/hrms/resignation",
    "Resignation Approval": "/hrms/resignation-approval",
    "Resignation Withdrawal": "/hrms/resignation-withdrawal",
    "Notice Period": "/hrms/notice-period",
    "Notice Period Waiver": "/hrms/notice-period-waiver",
    "Termination": "/hrms/termination",
    "Retirement": "/hrms/retirement",
    "Absconding": "/hrms/absconding",
    "Contract Expiry": "/hrms/contract-expiry",
    "Exit Checklist": "/hrms/exit-checklist",
    "Handover": "/hrms/handover",
    "Knowledge Transfer": "/hrms/knowledge-transfer",
    "Project Handover": "/hrms/project-handover",
    "Clearance": "/hrms/clearance",
    "IT & Asset Clearance": "/hrms/it-asset-clearance",
    "Finance Clearance": "/hrms/finance-clearance",
    "Exit Interview": "/hrms/exit-interview",
    "No Dues Certificate": "/hrms/no-dues-certificate",
    "Final Settlement": "/hrms/final-settlement",
    "Pending Salary": "/hrms/pending-salary",
    "Exit Leave Encashment": "/hrms/exit-leave-encashment",
    "Gratuity Calculation": "/hrms/gratuity-calculation",
    "Notice Pay Recovery": "/hrms/notice-pay-recovery",
    "Loan & Advance Recovery": "/hrms/loan-advance-recovery",
    "Settlement Approval": "/hrms/settlement-approval",
    "Settlement Payment": "/hrms/settlement-payment",
    "Relieving Letter": "/hrms/relieving-letter",
    "Experience Certificate": "/hrms/experience-certificate",
    "Settlement Statement": "/hrms/settlement-statement",
    "Employee Account Closure": "/hrms/employee-account-closure",
    "Exit History": "/hrms/exit-history",
    "Exit Reports": "/hrms/exit-reports",
    "Compliance Dashboard": "/hrms/compliance-dashboard",
    "Company Policies": "/hrms/company-policies",
    "Policy Versions": "/hrms/policy-versions",
    "Policy Documents": "/hrms/policy-documents",
    "Policy Approval": "/hrms/policy-approval",
    "Policy Publishing": "/hrms/policy-publishing",
    "Policy Assignment": "/hrms/policy-assignment",
    "Acknowledgements": "/hrms/acknowledgements",
    "My Policies": "/hrms/my-policies",
    "Compliance Calendar": "/hrms/compliance-calendar",
    "Compliance Register": "/hrms/compliance-register",
    "Statutory Forms": "/hrms/statutory-forms",
    "Compliance Submission": "/hrms/compliance-submission",
    "Compliance Renewal": "/hrms/compliance-renewal",
    "Employee Grievance": "/hrms/employee-grievance",
    "Grievance Resolution": "/hrms/grievance-resolution",
    "Disciplinary Action": "/hrms/disciplinary-action",
    "Show Cause Notice": "/hrms/show-cause-notice",
    "Warning Letters": "/hrms/warning-letters",
    "Committee Management": "/hrms/committee-management",
    "Confidential POSH Workflow": "/hrms/confidential-posh-workflow",
    "Compliance Reports": "/hrms/compliance-reports",
    "Payroll Dashboard": "/hrms/payroll-dashboard",
    "Employee Salary": "/hrms/employee-salary",
    "Salary Revisions": "/hrms/salary-revisions",
    "Payroll Period": "/hrms/payroll-period",
    "Attendance Summary": "/hrms/attendance-summary",
    "Leave & LOP": "/hrms/leave-lop",
    "Overtime": "/hrms/overtime",
    "Variable Earnings": "/hrms/variable-earnings",
    "Bonus & Incentives": "/hrms/bonus-incentives",
    "Loans & Advances": "/hrms/loans-advances",
    "Reimbursement": "/hrms/reimbursement",
    "Other Deductions": "/hrms/other-deductions",
    "Payroll Encashment": "/hrms/payroll-encashment",
    "Arrears": "/hrms/arrears",
    "Payroll Verification": "/hrms/payroll-verification",
    "Payroll Approval": "/hrms/payroll-approval",
    "Statutory Deductions": "/hrms/statutory-deductions",
    "Bank Payment": "/hrms/bank-payment",
    "Payment Reconciliation": "/hrms/payment-reconciliation",
    "Payroll Closing": "/hrms/payroll-closing",
    "Payroll Reports": "/hrms/payroll-reports",
    "CTC": "/hrms/employee-salary",
    "Monthly Salary": "/hrms/payroll",
    Payroll: "/hrms/payroll",
  },
  PMG: { "Project Master": "/pmg" },
};

const globalPaths: Record<string, string> = {
  roles: "roles",
  "role-hierarchy": "role-hierarchy",
  users: "users",
  "user-role-mapping": "user-roles",
  "module-master": "modules",
  "menu-master": "menus",
  "sub-menu-master": "sub-menus",
  "module-permission": "module-permission",
  "menu-permission": "menu-permission",
  "action-permission": "action-permission",
};
export function moduleName(module: PortalModule) {
  return module.code === "GLOBAL" ? "Global" : module.name;
}
export function destination(module: PortalModule, child: string, parent: string) {
  const hrms = (module.code || module.name) === "HRMS";
  if (hrms && (parent === "Reports" || parent === "Reports & Analytics")) {
    if (child === "Attendance") return "/hrms/attendance-reports";
    if (child === "Payroll") return "/hrms/payroll-reports";
    if (child === "Attrition") return "/hrms/exit-reports";
  }
  const index = module.menus.findIndex(([label]) => label === parent);
  const code = module.routes?.[index]?.[module.menus[index]?.[2].indexOf(child) ?? -1];
  if (module.code === "HRMS" && code) {
    const def = byCode.get(code);
    if (def) return def[1] === "companies" ? "/hrms/companies" : "/hrms/masters/" + def[1];
  }
  if (moduleName(module) === "Global") {
    const key = code || child.toLowerCase().split(" ").join("-");
    return Object.prototype.hasOwnProperty.call(globalPaths, key)
      ? "/global/" + globalPaths[key]
      : undefined;
  }
  const paths = destinations[hrms ? "HRMS" : module.name];
  return paths && Object.prototype.hasOwnProperty.call(paths, child) ? paths[child] : undefined;
}

export function routeModule(path: string) {
  if (path === "/hrms/profile" || path === "/hrms/password") return;
  if (path.startsWith("/global/") || path === "/hrms/roles" || path === "/hrms/super-admin")
    return "Global";
  if (path.startsWith("/hrms")) return "HRMS";
  if (path.startsWith("/pmg")) return "PMG";
  if (path.startsWith("/procurement")) return "Procurement";
  if (path.startsWith("/disciplines")) return "Engineering";
}

export function routeSelection(module: PortalModule, path: string, requested?: Selection) {
  const target = path.startsWith("/hrms/employees/") ? "/hrms/employees" : path;
  const choices = module.menus.flatMap(([parent, , children]) =>
    children.map((child) => ({ parent, child })),
  );
  return (
    choices.find(
      (item) =>
        item.parent === requested?.parent &&
        item.child === requested?.child &&
        destination(module, item.child, item.parent) === target,
    ) ??
    (target === "/"
      ? null
      : (choices.find((item) => destination(module, item.child, item.parent) === target) ?? null))
  );
}
