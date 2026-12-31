import { z } from "zod";

export const startSchema = z.object({
  application: z.string().uuid(),
  offer: z.string().uuid(),
  joining: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  manager: z.string().uuid().nullable(),
  employee_code: z.string().trim().max(32).regex(/^[A-Za-z0-9_-]*$/),
});

export const reasonSchema = z.string().trim().min(1).max(500);
