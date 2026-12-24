import { z } from "zod";

const amount = z.number().finite().min(0).max(9999999999.99).nullable();
const phone = z.string().max(25).refine((value) =>
  !value || /^\d{7,15}$/.test(value.replace(/[\s()+-]/g, "")), "Check the phone number.");

export const candidateSchema = z.object({
  first_name: z.string().trim().min(1, "Enter first name.").max(80),
  middle_name: z.string().max(80), last_name: z.string().max(80),
  email: z.union([z.literal(""), z.string().email()]),
  phone, alternate_phone: phone,
  current_ctc: amount, expected_ctc: amount,
  experience_years: z.number().min(0).max(99.99).nullable(),
  notice_days: z.number().int().min(0).max(32767).nullable(),
  draft_job: z.string().uuid().nullable(),
  submit: z.boolean(), reviewed: z.literal(true),
  education: z.array(z.object({
    qualification: z.string().uuid(), institute: z.string(), passing_year: z.number().int().min(1900).max(2200).nullable(),
  })),
  experience: z.array(z.object({
    employer: z.string().trim().min(1), position: z.string(),
    started_on: z.string().nullable(), ended_on: z.string().nullable(),
  }).refine((v) => !v.started_on || !v.ended_on || v.started_on <= v.ended_on, "Check employment dates.")),
}).passthrough().refine((v) => !v.submit || (v.draft_job && v.email), "Select a vacancy and enter an email to submit.");
