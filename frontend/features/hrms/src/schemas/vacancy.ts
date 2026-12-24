import { z } from "zod";

const optionalNumber = z.string().trim().transform((v) => v === "" ? null : Number(v))
  .pipe(z.number().finite().nonnegative().nullable());
const link = z.string().uuid().nullable();

export const vacancySchema = z.object({
  title: z.string().trim().min(1, "Enter a job title.").max(200),
  company: z.string().uuid("Select a company."),
  department: z.string().uuid("Select a department."),
  designation: z.string().uuid("Select a designation."),
  branch: link,
  grade: link,
  location: link,
  hiring_manager: link,
  qualification: link,
  employment_type_master: link,
  employment_type: z.enum(["full_time", "part_time", "contract", "intern"]),
  skills: z.array(z.string().uuid()),
  openings: z.coerce.number().int().min(1).max(32767),
  min_experience: optionalNumber,
  max_experience: optionalNumber,
  min_annual_ctc: optionalNumber,
  max_annual_ctc: optionalNumber,
  visibility: z.enum(["internal", "external", "both"]),
  closes_on: z.string().nullable(),
  description: z.string().trim(),
  responsibilities: z.string().trim(),
  requirements: z.string().trim(),
}).refine((v) => v.min_experience === null || v.max_experience === null || v.min_experience <= v.max_experience,
  "Minimum experience cannot exceed maximum experience.")
  .refine((v) => v.min_annual_ctc === null || v.max_annual_ctc === null || v.min_annual_ctc <= v.max_annual_ctc,
    "Minimum CTC cannot exceed maximum CTC.");
