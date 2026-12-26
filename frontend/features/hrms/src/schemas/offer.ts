import { z } from "zod";

const required = z.string().trim().min(1, "Fill in all required fields.");
export const draftSchema = z.object({
  application: z.string().uuid(), proposal: z.string().uuid(), previous: z.string().uuid().nullable(),
  prefix: z.string().regex(/^[A-Z0-9-]{1,24}$/, "Use uppercase letters, numbers or hyphens for the prefix."),
  letterhead: required, signatory: required, address: required, location: required, manager: required,
  department: required, designation: required, introduction: z.string().max(2000),
  offer_date: required, deadline: required, joining: required, configure: z.boolean(),
  validity: z.coerce.number().int().min(1).max(365), bonus: z.string().regex(/^\d+(\.\d{1,2})?$/),
}).refine(v => v.offer_date < v.deadline && v.deadline <= v.joining,
  "Choose an acceptance deadline after the offer date and on or before joining.");
export type OfferSetup = Omit<z.infer<typeof draftSchema>, "configure" | "introduction"> &
  { candidate: string; company: string; annual: string };
