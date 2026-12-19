import { z } from "zod";

const permissions = z.array(z.string());
export const roleSchema = z.object({
  id: z.string().uuid().optional(),
  name: z.string().trim().min(1, "Enter a role name.").max(80),
  permissions,
});
export const grantSchema = z.object({
  roles: z.array(z.string().uuid()),
  permissions,
  expires_at: z
    .string()
    .datetime()
    .refine((value) => Date.parse(value) > Date.now(), "Choose a future expiry.")
    .nullable(),
});
export const passwordSchema = z
  .object({
    current_password: z.string().min(1),
    new_password: z.string().min(8).max(256),
    confirm: z.string(),
  })
  .refine((v) => v.new_password === v.confirm, "Passwords must match.");

export const scopeSchema = z
  .object({
    role: z.string().uuid("Choose a role."),
    scope: z.enum(["company", "department", "team", "self"]),
    company: z.string().uuid().nullable(),
    department: z.string().uuid().nullable(),
    valid_from: z.string().datetime().optional(),
    expires_at: z.string().datetime().nullable(),
  })
  .refine(
    (v) =>
      !v.expires_at ||
      Date.parse(v.expires_at) > Math.max(Date.now(), v.valid_from ? Date.parse(v.valid_from) : 0),
    "Choose an expiry after the start and the current time.",
  );
