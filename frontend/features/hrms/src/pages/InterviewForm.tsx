import { DateControl } from "@platform/ui";
import { useState, type FormEvent } from "react";
import { useInterviewAction, useInterviewOptions } from "../api";
import { ErrorNote } from "../components/common";
import { interviewSchema } from "../schemas/interview";
import type { InterviewSlot } from "../types";

type Props = {
  scope: string; company: string; application: string; previous?: InterviewSlot; close: (saved?: boolean) => void;
};

export function InterviewForm({ scope, company, application, previous, close }: Props) {
  const options = useInterviewOptions(scope);
  const action = useInterviewAction();
  const [mode, setMode] = useState(previous?.mode ?? "online");
  const [issue, setIssue] = useState("");
  const people = options.data?.people.filter((p) => p.company === company) ?? [];
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (action.isPending) return;
    const data = new FormData(e.currentTarget);
    const parsed = interviewSchema.safeParse({
      kind: previous?.kind ?? data.get("kind"), starts_at: data.get("starts_at"), duration: Number(data.get("duration")),
      coordinator: data.get("coordinator"), panel: data.getAll("panel"), venue: data.get("venue"), mode,
      instructions: data.get("instructions"), reason: data.get("reason") ?? "",
    });
    if (!parsed.success) return setIssue(parsed.error.issues[0]?.message ?? "Check the fields.");
    setIssue("");
    action.mutate({
      path: previous ? "interviews/" + previous.id + "/reschedule/" : "interviews/",
      json: { ...parsed.data, application, starts_at: new Date(parsed.data.starts_at).toISOString() },
    }, { onSuccess: () => close(true) });
  }
  return <form onSubmit={submit} className="iv-box">
    <h3>{previous ? "Reschedule round " + previous.number : "Schedule interview"}</h3>
    <div className="iv-grid">
      {previous ? <p>{previous.type_name}</p> : <label>Interview type<select required name="kind">
        <option value="">Select type</option>
        {options.data?.types.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
      </select></label>}
      <label>Start ({Intl.DateTimeFormat().resolvedOptions().timeZone})
        <DateControl required name="starts_at" type="datetime-local" /></label>
      <label>Duration in minutes<input required name="duration" type="number" min={10} max={480}
        defaultValue={previous ? (Date.parse(previous.ends_at) - Date.parse(previous.starts_at)) / 60000 : 45} /></label>
      <label>Mode<select value={mode} onChange={(e) => setMode(e.target.value)}>
        <option value="online">Online</option><option value="offline">In person</option>
        <option value="telephone">Telephone</option>
      </select></label>
      <label>{mode === "online" ? "Meeting link" : mode === "offline" ? "Location" : "Call instructions"}
        <input key={mode} required name="venue" maxLength={500} type={mode === "online" ? "url" : "text"}
          defaultValue={mode === previous?.mode ? previous.venue : ""} /></label>
      <label>Coordinator<select name="coordinator" required key={people.length} defaultValue={previous?.coordinator}>
        <option value="">Select employee</option>
        {people.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
      </select></label>
    </div>
    <fieldset><legend>Panel members</legend><div className="iv-grid iv-members">
      {people.map((p) => <label key={p.id}><input type="checkbox" name="panel" value={p.id}
        defaultChecked={previous?.panel.some((m) => m.id === p.id)} /> {p.name}</label>)}
      {!people.length && <p>No eligible employees loaded.</p>}
    </div></fieldset>
    <label>Instructions shared with candidate and panel
      <textarea name="instructions" maxLength={2000} defaultValue={previous?.instructions} /></label>
    {previous && <label>Reason for change<input name="reason" maxLength={1000} required /></label>}
    {issue && <p role="alert">{issue}</p>}
    <ErrorNote error={options.error ?? action.error} />
    <div className="iv-bar">
      <button disabled={action.isPending} type="button" onClick={() => close()}>Back</button>
      <button disabled={action.isPending || !options.data} className="iv-primary">Save schedule</button>
    </div>
    <small>This prepares an invitation for manual delivery. No email is sent.</small>
  </form>;
}
