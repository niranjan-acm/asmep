import { z } from "zod";

// PATCH sends only changed fields. Empty optional text clears the stored value.
export const masterSchema = z
  .object({
    name: z.string().trim().min(1, "Enter a name.").optional(),
    code: z.string().trim().min(1, "Enter a code.").optional(),
    company: z.string().uuid().optional(),
    location: z.string().uuid().nullable().optional(),
    is_active: z.boolean().optional(),
    annual_quota: z.coerce.number().nonnegative().optional(),
    max_carry_forward: z.coerce.number().nonnegative().optional(),
    level: z.coerce.number().int().nonnegative().optional(),
    grace_minutes: z.coerce.number().int().nonnegative().optional(),
    full_day_minutes: z.coerce.number().int().nonnegative().optional(),
    half_day_minutes: z.coerce.number().int().nonnegative().optional(),
  })
  .catchall(z.union([z.string(), z.boolean()]));
