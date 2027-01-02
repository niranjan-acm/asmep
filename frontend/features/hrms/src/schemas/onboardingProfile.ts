import { z } from "zod";

export const sections = {
  personal: "Personal Information", addresses: "Address Details",
  emergency: "Emergency Contacts", family: "Family Details",
  education: "Education", training: "Professional Training",
  experience: "Previous Employment", skills: "Skills & Languages",
  bank: "Bank Details", kyc: "KYC Details", other: "Additional Information",
  references: "Professional References",
};
export type Section = keyof typeof sections;
export const steps = Object.keys(sections) as Section[];
export const fields: Record<string, string> = {
  personal: "first_name* middle_name last_name date_of_birth* gender* phone*",
  details: "nationality* blood_group marital_status* wedding_anniversary",
  addresses: "address_type* address_line_1* address_line_2 city* state* country* postal_code* telephone mobile personal_email",
  emergency: "contact_name* mobile* address relationship",
  family: "relationship* full_name* occupation date_of_birth blood_group is_dependent",
  education: "qualification* specialization institute_name* institute_location from_year to_year* grade percentage",
  training: "organization* program* location from_date to_date conducted_by",
  experience: "organization_name* location designation* annual_ctc from_date* to_date reason_for_leaving",
  skills: "skill* proficiency_level experience_years remarks",
  languages: "language* can_read can_write can_speak",
  bank: "account_holder_name* bank_name* account_number* ifsc_code* branch account_type*",
  kyc: "pan aadhaar passport_number passport_issue passport_expiry passport_place licence_number licence_issue licence_expiry licence_place",
  other: "computer_proficiency special_training thesis_project additional_information hobbies_interests previously_applied* previous_applied_position is_convicted* conviction_details has_major_illness* illness_details",
  references: "name* address phone email designation* organization*",
};
export const single = ["personal", "details", "bank", "kyc", "other", "addresses"];
export const optional = ["family", "training", "experience"];
export const confidential = ["account_number", "pan", "aadhaar", "passport_number", "licence_number",
  "conviction_details", "illness_details"];
export const labels: Record<string, string> = {
  ifsc_code: "IFSC", pan: "PAN", aadhaar: "Aadhaar number", annual_ctc: "Annual CTC (₹)",
  is_convicted: "Have you been convicted of a crime?", has_major_illness: "Do you have a major illness?",
  previously_applied: "Have you applied here before?", previous_applied_position: "Previous position applied for",
  is_dependent: "Dependent", licence_number: "Driving licence number", licence_place: "Licence place or country of issue",
  passport_place: "Passport place or country of issue", mobile: "Mobile number", phone: "Phone number",
};
export function label(key: string) {
  return labels[key] ?? key.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());
}
export const conditions: Record<string, string> = {
  conviction_details: "is_convicted", illness_details: "has_major_illness",
  previous_applied_position: "previously_applied",
};
export const options: Record<string, string[]> = {
  gender: ["male", "female", "other"], account_type: ["savings", "current"],
  marital_status: ["single", "married", "divorced", "widowed", "other"],
  ...Object.fromEntries(["can_read","can_write","can_speak","is_dependent", ...Object.values(conditions)]
    .map(k => [k, ["yes", "no"]])),
};
export const draft = z.record(z.string(), z.array(z.record(z.string(), z.string().max(4000))).max(50));
