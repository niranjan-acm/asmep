import { z } from "zod";

export const leaveApplication = z.object({
  start_date:z.string().min(10), end_date:z.string().min(10), part:z.enum(["full","am","pm"]),
  leave_type:z.string().uuid(), reason:z.string().trim().min(1).max(2000),
  contact:z.string().max(120), handover:z.string().max(2000),
}).refine(v=>v.start_date<=v.end_date && (v.part==="full" || v.start_date===v.end_date),
  "Check the dates. Half days require one date.");

export const leaveAction = z.object({op:z.string().min(1), payload:z.record(z.unknown())});
export const policyFields = z.object({
  name:z.string().trim().min(1), company:z.string().uuid(), effective:z.string().min(10),
  leave_type:z.string().uuid(), stages:z.array(z.string()).min(1),
  minimum:z.coerce.number().positive(), maximum:z.coerce.number().positive(),
}).passthrough().refine(p=>p.minimum<=p.maximum,"Minimum cannot exceed maximum.");
