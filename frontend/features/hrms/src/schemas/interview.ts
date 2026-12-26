import { z } from "zod";

export const interviewSchema = z.object({
  kind: z.string().uuid("Select an interview type."),
  starts_at: z.string().refine((date) => Date.parse(date) > Date.now(), "Choose a future interview time."),
  duration: z.number().int().min(10).max(480),
  mode: z.enum(["online", "offline", "telephone"]),
  venue: z.string().trim().min(1, "Enter a meeting link, location or telephone instructions.").max(500),
  panel: z.array(z.string().uuid()).min(1, "Choose a panel member."),
  coordinator: z.string().uuid("Choose a coordinator."),
  instructions: z.string().trim().max(2000),
  reason: z.string().trim().max(1000),
}).refine((data) => data.mode !== "online" || /^https:\/\//i.test(data.venue), "Enter an HTTPS meeting URL.");

const rating = z.number().int().min(1).max(5);
export const feedbackSchema = z.object({
  technical: rating, communication: rating, experience: rating, problem_solving: rating, overall: rating,
  recommendation: z.enum(["select", "reject", "hold", "next_round"]),
  remarks: z.string().trim().min(1, "Enter feedback remarks.").max(3000),
});

export const decisionSchema = z.object({
  status: z.string().min(1), reason: z.string().trim().max(1000),
}).refine((data) => !["hold", "rejected", "withdrawn"].includes(data.status) || !!data.reason, "Enter a reason.");
