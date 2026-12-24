export type Row = {
  id: string;
  is_active: boolean;
  [key: string]: string | boolean | number | number[] | string[] | null;
};
export const masters = [
  ["Company", "companies", "company-master", "Company", "company_code", "name"],
  ["Branch", "branches", "branches", "Branch", "branch_code", "branch_name"],
  ["Department", "departments", "departments", "Department", "code", "name"],
  ["Designation", "designations", "designations", "Designation", "designation_code", "name"],
  ["Grade", "grades", "grades", "Grade", "grade_code", "grade_name"],
  [
    "EmploymentType",
    "employment-types",
    "employment-types",
    "Employment Type",
    "type_code",
    "type_name",
  ],
  [
    "EmployeeStatus",
    "employee-statuses",
    "employee-statuses",
    "Employee Status",
    "status_code",
    "status_name",
  ],
  ["Project", "projects", "project-sites", "Project", "code", "name"],
  ["Location", "locations", "work-locations", "Work Location", "location_code", "name"],
  [
    "DocumentType",
    "document-types",
    "document-types",
    "Document Type",
    "document_code",
    "document_name",
  ],
  [
    "Relationship",
    "relationships",
    "relationships",
    "Relationship",
    "relationship_code",
    "relationship_name",
  ],
  [
    "Qualification",
    "qualifications",
    "qualifications",
    "Qualification",
    "qualification_code",
    "qualification_name",
  ],
  ["Skill", "skills", "skills", "Skill", "skill_code", "skill_name"],
  [
    "RecruitmentSource",
    "recruitment-sources",
    "recruitment-sources",
    "Recruitment Source",
    "source_code",
    "source_name",
  ],
  ["InterviewType", "interview-types", "interview-types", "Interview Type", "type_code", "type_name"],
] as const;
export type Master = (typeof masters)[number];
export const byResource = new Map<string, Master>(masters.map((m) => [m[1], m]));
export const byCode = new Map<string, Master>(masters.map((m) => [m[2], m]));
export const api = (key: string) =>
  key === "projects" ? "/api/v1/pmg/project-masters/" : "/api/v1/hrms/" + key + "/";

export type Field = { key: string; label: string; type: string; required: boolean; extra?: string };
const title = (key: string) =>
  key
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
const labels: Record<string, string> = {
  legal_name: "Registered name",
  cin: "CIN",
  gstin: "GSTIN",
  pan: "PAN",
  tan: "TAN",
  tax_id: "Tax ID",
  logo: "Logo file path",
  name: "Name",
  parent: "Parent department",
  head: "Department head",
  branch_head: "Branch head",
  company_id: "Company",
  branch_id: "Branch",
  project_id: "Project",
  project_manager_id: "Project manager",
  location_type: "Location type",
  geofence_radius: "Geofence radius (m)",
  allowed_file_types: "File types (pdf, jpg)",
  max_file_size_mb: "Maximum size (MB)",
  is_terminal: "Terminal status",
  is_head_office: "Head office",
  is_mandatory: "Mandatory",
  requires_expiry_date: "Requires expiry date",
  requires_verification: "Requires verification",
};
const definitions: Record<string, string> = {
  companies:
    "legal_name:200 incorporation_date:date email:email phone:tel website:url logo:500 address:area cin:21 gstin:15 pan:10 tan:10 registration_number:64 tax_id:64 country!:2 currency!:3 timezone!:64 weekly_off_days:days",
  branches:
    "company!:companies branch_head:employees is_head_office:check email:email phone:tel postal_code:10 city:100 state:100 country:100 address:area",
  departments: "company!:companies parent:departments head:employees description:area",
  designations: "company!:companies level!:number:0 description:area",
  grades: "company!:companies grade_level!:number:1 description:area",
  "employment-types": "description:area",
  "employee-statuses": "is_terminal:check description:area",
  projects:
    "company_id!:companies branch_id:branches client_name:200 project_manager_id:employees status!:choice:planned,active,on_hold,completed start_date:date expected_end_date:date actual_end_date:date description:area",
  locations:
    "company!:companies branch:branches project_id:projects location_type!:choice:office,site,client city:80 state:80 country:2 timezone!:50 latitude:coordinate longitude:coordinate geofence_radius:number:1 geofence_enabled:check address:area",
  "document-types":
    "category!:50 is_mandatory:check requires_verification:check requires_expiry_date:check allowed_file_types:extensions max_file_size_mb!:number:1 description:area",
  relationships: "description:area",
  qualifications: "qualification_level!:50 description:area",
  skills: "skill_category!:100 description:area",
  "recruitment-sources": "description:area",
  "interview-types": "description:area",
};
export function fieldsFor(master: Master): Field[] {
  const [, resource, , , code, name] = master;
  const codeSize = resource === "projects" ? 32 : resource === "document-types" ? 30 : 20;
  const size: Record<string, number> = {
    companies: 200,
    relationships: 50,
    branches: 150,
    "document-types": 150,
    locations: 150,
    projects: 200,
    designations: 120,
    departments: 120,
  };
  return (
    code +
    "!:" +
    codeSize +
    " " +
    name +
    "!:" +
    (size[resource] || 100) +
    " " +
    definitions[resource]
  )
    .split(" ")
    .map((entry) => {
      const [raw, type, extra] = entry.split(":");
      const key = raw.replace("!", "");
      return {
        key,
        type,
        extra,
        required: raw.endsWith("!"),
        label: key === code ? "Code" : key === name ? "Name" : labels[key] || title(key),
      };
    });
}
export const defaults: Record<string, string> = {
  currency: "INR",
  country: "IN",
  timezone: "Asia/Kolkata",
  level: "1",
  max_file_size_mb: "5",
  status: "planned",
  location_type: "office",
};
export function display(row: Row, key: string) {
  if (key === "employees") return [row.employee_code, row.full_name].filter(Boolean).join(" · ");
  const m = byResource.get(key);
  return m ? [row[m[4]], row[m[5]]].filter(Boolean).join(" · ") : row.id;
}
export const isLink = (field: Field) => field.type === "employees" || byResource.has(field.type);
export const columnKeys: Record<string, string[]> = {
  companies: ["email", "phone", "timezone"],
  branches: ["company", "city", "branch_head", "is_head_office"],
  departments: ["company", "parent", "head"],
  designations: ["company", "level"],
  grades: ["company", "grade_level"],
  projects: ["company_id", "branch_id", "client_name", "status"],
  locations: ["company", "branch", "location_type", "geofence_enabled"],
  "employee-statuses": ["is_terminal", "description"],
  "document-types": ["category", "is_mandatory", "max_file_size_mb"],
  qualifications: ["qualification_level"],
  skills: ["skill_category"],
  "recruitment-sources": ["description"],
  "interview-types": ["description"],
};
