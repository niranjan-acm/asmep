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
    Shifts: "/hrms/settings",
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
    "Mobile Punch": "/hrms/attendance",
    Regularization: "/hrms/attendance",
    "Leave Balance": "/hrms/leave",
    Applications: "/hrms/leave",
    Approvals: "/hrms/approvals",
    Payslips: "/hrms/payslips",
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
      : "/";
  }
  return destinations[module.name]?.[child] ?? "/";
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
