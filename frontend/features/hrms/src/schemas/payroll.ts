import { z } from "zod";

export const periodCommand = z.object({
  month: z.string().regex(/^\d{4}-(0[1-9]|1[0-2])-01$/),
  company: z.string().uuid(),
  menu: z.string().min(1),
  op: z.string().min(1),
  version: z.number().int().nonnegative(),
  amount: z.coerce.number().nonnegative().optional(),
  name: z.string().trim().max(120).optional(),
  reference: z.string().trim().max(120).optional(),
  reason: z.string().trim().max(1000).optional(),
}).passthrough();

export type Row = Record<string, unknown>;
export type Option = { id: string; name: string };
export type Line = { name: string; value: string; calc_type: string; kind: string };
export interface Workspace {
  companies: Option[];
  rows: Row[];
  reports: string[];
  blockers?: string[];
  cutoff?: string;
  version?: number;
  status?: string;
  totals?: { employees?: number; net?: string };
  people?: Option[];
  comp?: {id:string;employee_id:string;worked:string;days:string}[];
  cash?: {id: string; employee_id: string; amount: string; days: string}[];
  templates?: (Option & {category: string; kind: string; basis: string; amount: string})[];
  history?: Row[];
  add?: boolean;
  approve?: boolean;
}
