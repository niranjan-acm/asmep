/** @typedef {[string, string, string[]]} PortalMenu */
/** @typedef {{ name: string, icon: string, menus: PortalMenu[], routes?: string[][], code?: string }} PortalModule */
/** @typedef {"*" | Record<string, "*" | Record<string, "*" | string[]>>} Access */

/** @type {PortalModule[]} */
export const MODULES = [
  {
    name: "HRMS",
    icon: "users",
    menus: [
      [
        "Core Master Setup",
        "db",
        [
          "Company Master",
          "Employment Types",
          "Employee Statuses",
          "Work Locations",
          "Document Types",
          "Relationships",
          "Qualifications",
          "Skills",
          "Departments",
          "Designations",
          "Grades",
          "Branches",
          "Project Sites",
          "CTC Configuration",
        ],
      ],
      ["Employee Management", "user", ["Employee Master"]],
      [
        "Recruitment & Onboarding",
        "useradd",
        ["Candidates", "CTC Calculation", "Offers", "Pre-Onboarding", "Joining Forms", "Document Verification", "Joining Confirmation", "Appointment Letters", "Employee Activation", "Vacancy Management",
          "Job Applications", "Interview Schedule", "My Interviews", "Selected Candidates"],
      ],
      ["Attendance Management", "clock", ["Mobile Punch", "Late Coming", "Regularization", "Shifts", "Geo-fencing"]],
      [
        "Leave Management",
        "calendar",
        ["Leave Balance", "Applications", "Approvals", "EL Deductions", "LOP"],
      ],
      [
        "Payroll & Compensation",
        "wallet",
        ["CTC", "Monthly Salary", "Statutory Deductions", "Payslips", "Salary Revisions"],
      ],
      ["Performance Management", "target", ["Employee Ratings", "Appraisal", "Increments", "KRA", "KPI"]],
      [
        "HR Policies & Compliance",
        "shield",
        ["Policy Versions", "Acknowledgements", "Statutory Forms", "Confidential POSH Workflow"],
      ],
      [
        "Employee Engagement",
        "users",
        ["Events", "Annual Budgets", "Expenses", "Engagement Calendar"],
      ],
      [
        "Exit Management",
        "exit",
        ["Resignation", "Notice Period", "Handover", "Clearance", "Final Settlement"],
      ],
      [
        "Reports & Analytics",
        "chart",
        ["Headcount", "Attendance", "Payroll", "Attrition", "Management Reports"],
      ],
    ],
  },
  {
    name: "PMG",
    icon: "clip",
    menus: [
      ["Project Setup", "target", ["Project Master", "Work Breakdown", "Budget Baseline"]],
      ["Planning & Scheduling", "calendar", ["Schedule", "Milestones", "Resource Plan"]],
      ["Progress Tracking", "chart", ["Daily Progress", "Weekly Progress", "Delay Analysis"]],
      ["Billing & Cost", "wallet", ["RA Bills", "Cost Control", "Variation Orders"]],
      ["Reports", "doc", ["Project Status", "MIS Reports"]],
    ],
  },
  {
    name: "Procurement",
    icon: "cart",
    menus: [
      ["Vendor Management", "users", ["Vendor Master", "Vendor Registration", "Vendor Evaluation"]],
      ["Purchase Requisition", "doc", ["Create PR", "PR Approval"]],
      ["RFQ & Comparison", "chart", ["RFQ", "Quotation Comparison", "Negotiation"]],
      ["Purchase Orders", "cart", ["Create PO", "PO Approval", "PO Amendments"]],
      ["Stores & GRN", "db", ["GRN", "Material Issue", "Stock Ledger"]],
      ["Procurement Reports", "chart", ["Spend Analysis", "Pending POs"]],
    ],
  },
  {
    name: "Engineering",
    icon: "gear",
    menus: [
      ["Engineering Masters", "db", ["Disciplines", "Drawing Types", "Material Specs"]],
      ["Architecture", "doc", ["Drawing Register", "BOQ", "Inspections", "Technical Queries"]],
      ["Electrical", "gear", ["Drawing Register", "BOQ", "Inspections", "Technical Queries"]],
      ["Plumbing", "db", ["Drawing Register", "BOQ", "Inspections", "Technical Queries"]],
      ["Structural", "shield", ["Drawing Register", "BOQ", "Inspections", "Technical Queries"]],
      ["Engineering Reports", "chart", ["Drawing Status", "BOQ Summary"]],
    ],
  },
  {
    name: "Global",
    icon: "lock",
    menus: [
      ["Role Management (RBAC)", "lock", ["Roles", "Role Hierarchy"]],
      ["User Management", "users", ["Users", "User Role Mapping"]],
      ["Module & Menu Setup", "db", ["Module Master", "Menu Master", "Sub Menu Master"]],
      [
        "Permission Management",
        "shield",
        ["Module Permission", "Menu Permission", "Action Permission"],
      ],
    ],
  },
];

/** @type {Record<string, {actions: string[], allow: Access}>} */
export const PERMS = {
  /* allow: '*' = everything, or { Module: '*' | { Menu: '*' | [sub menus] } } */
  "Super Admin": { actions: ["View", "Add", "Edit", "Delete", "Approve"], allow: "*" },
  "HR Manager": { actions: ["View", "Add", "Edit", "Approve"], allow: { HRMS: "*" } },
  Employee: {
    actions: ["View", "Add"],
    allow: {
      HRMS: {
        "Leave Management": ["Leave Balance", "Applications"],
        "Attendance Management": ["Mobile Punch", "Regularization"],
        "Payroll & Compensation": ["Payslips"],
      },
    },
  },
  "Site Engineer": {
    actions: ["View", "Add"],
    allow: {
      PMG: { "Progress Tracking": "*" },
      Engineering: { Architecture: "*", Electrical: "*", Plumbing: "*", Structural: "*" },
    },
  },
  "Procurement Officer": { actions: ["View", "Add", "Edit"], allow: { Procurement: "*" } },
};

/** @param {PortalModule} module @param {string} parent */
export function menuLabel(module, parent) {
  if ((module.code === "HRMS" || module.name === "HRMS") && parent === "Attendance & Shift Management")
    return "Attendance Management";
  if ((module.code === "GLOBAL" || module.name === "Global") && parent === "Role Management (RBAC)")
    return "Role Management";
  return parent;
}

export const UI = {
  brand: "asmep",
  tagline: "Trusted Partner",
  navigation: "Main",
  dashboard: "Dashboard",
  menu: "Menu",
  selected: "Modules, selected: ",
  employee: "Employee Name",
  assign: "Assign To",
  assignments: ["SELF", "MY TEAM"],
  preview: "Preview as Role",
  role: "Role",
  actions: "Allowed actions",
  previous: "Previous month",
  next: "Next month",
  today: "Today",
  views: ["Month", "Week", "Day", "List"],
  months:
    "JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER".split(
      " ",
    ),
  weekdays: ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"],
};

/** @param {Access} allow */
export function visibleModules(allow) {
  return MODULES.flatMap((module) => {
    const rule = allow === "*" ? "*" : allow[module.name];
    if (!rule) return [];
    /** @type {PortalMenu[]} */
    const menus = [];
    for (const [label, icon, children] of module.menus) {
      const items = rule === "*" ? "*" : rule[label];
      if (items) {
        menus.push([
          label,
          icon,
          items === "*" ? children : children.filter((child) => items.includes(child)),
        ]);
      }
    }
    return menus.length ? [{ ...module, menus }] : [];
  });
}
