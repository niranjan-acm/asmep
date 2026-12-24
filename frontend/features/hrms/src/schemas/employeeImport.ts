import { z } from "zod";

export const employeeImportFile = z
  .instanceof(File, { message: "Choose an Excel workbook." })
  .refine((file) => /\.xlsx$/i.test(file.name), "Choose an .xlsx workbook.")
  .refine((file) => file.size > 0, "The workbook is empty.")
  .refine((file) => file.size <= 5 * 1024 * 1024, "Choose a workbook up to 5 MiB.");

export const importHistoryFilters = z.object({
  company_id: z.union([z.string().uuid(), z.literal("")]),
  search: z.string().trim().max(40),
  mode: z.enum(["", "create", "update", "upsert", "validate"]),
  status: z.string(),
  date_from: z.string(),
  date_to: z.string(),
}).refine((v) => !v.date_from || !v.date_to || v.date_from <= v.date_to, {
  message: "Choose an end date on or after the start date.",
});

export const employeeImportSchema = z.object({
  companyId: z.string().uuid("Select a company."),
  mode: z.enum(["create", "update", "upsert", "validate"]),
  file: employeeImportFile,
});
