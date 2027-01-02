import { z } from "zod";

export type Question = { id: string; title: string; kind: string; options: string[] };
export type Row = Record<string, string | boolean | number | null | Question[]> & { id: string };
export type Workspace = {
  company: string;
  manager: boolean;
  cards: Record<string, string | number>;
  companies: [string, string][];
  today: string;
  commands: Record<string, string[]>;
  choices: Record<string, [string, string][]>;
  rows: Row[];
};
export type Result = {
  filename?: string;
  data?: string;
  results?: { question: string; counts: Record<string, number> }[];
  history?: { actor: string; action: string; date: string; note: string }[];
};

export const dateFields = ["effective", "start", "end", "incurred", "billed", "paid", "from_date", "to_date"];
export function validate(fields: string[], values: Record<string, string>) {
  const shape: Record<string, z.ZodTypeAny> = {};
  for (const field of fields) {
    const key = field.replace("?", "");
    if (key === "answers") continue;
    const label = key.replaceAll("_", " ");
    const limit = key === "pdf" ? 6990508 : ["note", "details", "feedback", "response", "options", "months"].includes(key) ? 8000 : 180;
    let check = z.string().trim().min(1, "Enter " + label).max(limit);
    if (dateFields.includes(key)) check = check.regex(/^\d{4}-\d{2}-\d{2}$/, "Enter a valid date");
    shape[key] = field.endsWith("?") ? check.or(z.literal("")).optional() : check;
  }
  return z.object(shape).safeParse(values);
}
