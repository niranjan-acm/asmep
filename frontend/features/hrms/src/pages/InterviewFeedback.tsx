import { useState, type FormEvent } from "react";
import { useInterviewAction } from "../api";
import { feedbackSchema } from "../schemas/interview";
import { ErrorNote } from "../components/common";
import type { PanelFeedback } from "../types";

const ratings = [
  ["technical", "Technical knowledge"], ["communication", "Communication"],
  ["experience", "Experience"], ["problem_solving", "Problem solving"], ["overall", "Overall"],
] as const;

export function FeedbackDetails({ item }: { item: PanelFeedback }) {
  return <div className="iv-box">
    <strong>{item.recommendation.replace("_", " ")}</strong>
    <p>{ratings.map(([key, label]) => label + " " + item[key] + "/5").join(" · ")}</p>
    <p>{item.remarks}</p>
  </div>;
}

export function InterviewFeedback({ id }: { id: string }) {
  const action = useInterviewAction();
  const [issue, setIssue] = useState("");
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const parsed = feedbackSchema.safeParse({
      ...Object.fromEntries(ratings.map(([key]) => [key, Number(data.get(key))])),
      remarks: data.get("remarks"), recommendation: data.get("recommendation"),
    });
    if (!parsed.success) return setIssue(parsed.error.issues[0]?.message ?? "Check ratings.");
    if (!window.confirm("Submit final feedback? It cannot be edited later.")) return;
    setIssue("");
    action.mutate({ path: "my-interviews/" + id + "/feedback/", json: parsed.data });
  }
  return <form onSubmit={submit} className="iv-box">
    <div className="iv-grid">
      {ratings.map(([key, label]) => <label key={key}>{label}
        <select name={key} required><option value="">Rate 1 to 5</option>
          {[1, 2, 3, 4, 5].map((v) => <option key={v}>{v}</option>)}
        </select>
      </label>)}
      <label>Recommendation<select name="recommendation" required>
        <option value="">Choose</option><option value="select">Select</option>
        <option value="reject">Reject</option><option value="hold">Hold</option>
        <option value="next_round">Next round</option>
      </select></label>
    </div>
    <label>Remarks<textarea name="remarks" required maxLength={3000} /></label>
    {issue && <p role="alert">{issue}</p>}
    <ErrorNote error={action.error} />
    <button disabled={action.isPending} className="iv-primary">Submit feedback</button>
  </form>;
}
