import { z } from "zod";

const money = z.string().regex(/^\d{1,10}(\.\d{1,2})?$/, "Enter a non-negative amount with up to two decimals.");
const rate = z.string().regex(/^\d{1,3}(\.\d{1,4})?$/, "Enter a valid percentage.")
  .refine((value) => Number(value) <= 100, "Rates cannot exceed 100%.");

export const configurationSchema = z.object({
  name: z.string().trim().min(1, "Enter a configuration name.").max(120),
  company: z.string().uuid(),
  effective_from: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Choose an effective date."),
  basic_percent: rate,
  hra_percent: rate,
  employee_pf_percent: rate,
  employer_pf_percent: rate,
  fixed_pf: money,
  esi_limit: money,
  employee_esi_percent: rate,
  employer_esi_percent: rate,
  gratuity_percent: rate,
  allowance_slabs: z.array(z.object({ gross_from: money, conveyance: money, medical: money })).min(1).max(100),
  professional_tax_slabs: z.array(z.object({ location: z.string().uuid(), gross_from: money, amount: money })).max(500),
}).refine((value) => {
  const bands = new Map<string, number[]>([["allowances", value.allowance_slabs.map((row) => Number(row.gross_from))]]);
  for (const row of value.professional_tax_slabs) {
    bands.set(row.location, [...(bands.get(row.location) ?? []), Number(row.gross_from)]);
  }
  return Array.from(bands.values()).every((starts) => starts.includes(0) && starts.length === new Set(starts).size);
}, "Start each set of slabs at zero and use unique gross thresholds.");

export const calculationSchema = z.object({
  mode: z.enum(["monthly_gross", "annual_ctc", "annual_ctc_fixed_pf"]),
  amount: money.refine((value) => Number(value) > 0, "Enter a positive salary."),
  monthly_professional_tax: money,
  monthly_reimbursement: money,
  annual_variable_pay: money,
  annual_estimated_tds: money,
});

export type CTCForm = z.infer<typeof configurationSchema>;
export type CTCInputs = z.infer<typeof calculationSchema>;
