import { z } from "zod";

export const profileCommand = z
  .object({
    operation: z.enum([
      "add",
      "edit",
      "delete",
      "verify",
      "submit",
      "approve",
      "return",
      "activate",
    ]),
    note: z.string().trim().max(1000).optional(),
    row_id: z.string().uuid().optional(),
    values: z.record(z.union([z.string(), z.boolean(), z.null()])).optional(),
  })
  .refine((data) => data.operation !== "return" || !!data.note, {
    message: "Add a correction note.",
  });
