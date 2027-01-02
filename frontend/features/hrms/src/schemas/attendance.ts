import { z } from "zod";

const clock = z.string().regex(/^\d{2}:\d{2}$/);
const minutes = z.coerce.number().int().min(1).max(1440);
export const policySchema = z.object({
  start: clock, end: clock, full: minutes, half: minutes,
  grace: z.coerce.number().int().min(0).max(1440),
  window: z.coerce.number().int().min(0).max(365),
  effective: z.string().min(10), location: z.string().transform(v => v || null),
}).refine(v => v.start < v.end && v.half < v.full, "Check the time range and thresholds.");

export const manualSchema = z.object({
  employee: z.string().uuid(), day: z.string().min(10), start: clock, end: clock,
  reason: z.string().trim().min(1).max(255), mode: z.enum(["Office","OD","WFH"]),
}).refine(v => v.start < v.end, "Check-out must follow check-in.");
