import { z } from "zod";

const password = z.string().min(8, "Use at least 8 characters.").max(128);
export const credentials = z.object({
  login: z.string().trim().min(1, "Enter your login ID.").max(100),
  password: z.string().min(1, "Enter your password.").max(128),
});
export const newPassword = z.object({
  password, confirm: z.string(),
}).refine(value => value.password === value.confirm, { message: "Passwords do not match." });
