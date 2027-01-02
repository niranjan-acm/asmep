import { displayDate, displayTimestamp } from "@platform/ui";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { apiFetch } from "@platform/api-client";
import { HR } from "../api";
import { reasonSchema } from "../schemas/preOnboarding";
import { InvitationControls } from "./InvitationControls";
import type { OnboardingRow } from "../types";
import { ErrorNote, useAccess } from "./common";

type Props = {
  row: OnboardingRow; scope: string; busy: boolean;
  end: (action: string, reason: string) => void;
};
type Event = { event: string; reason: string; created_at: string };
type Salary = { monthly: Record<string,string>; annual: Record<string,string> };
function money(value?: string | null) {
  return value == null ? "Unavailable" : "₹" + Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2 });
}

export function PreOnboardingDetails({ row, scope, busy, end }: Props) {
  const { can } = useAccess();
  const [reason, setReason] = useState("");
  const [panel, setPanel] = useState("");
  const [error, setError] = useState("");
  const url = HR + "/onboarding-cases/" + row.id + "/";
  const history = useQuery({
    queryKey: ["hrms", "onboarding-cases", scope, row.id, "history"],
    enabled: panel === "history", gcTime: 0, retry: false,
    queryFn: ({ signal }) => apiFetch<Event[]>(url + "history/", { signal }),
  });
  const salary = useQuery({
    queryKey: ["hrms", "onboarding-cases", scope, row.id, "salary"],
    enabled: panel === "salary", gcTime: 0, retry: false,
    queryFn: ({ signal }) => apiFetch<Salary>(url + "salary/", { signal }),
  });
  function decide(action: string) {
    const parsed = reasonSchema.safeParse(reason);
    if (!parsed.success) return setError("Enter a reason to release this opening.");
    setError("");
    if (window.confirm("Release the opening for " + row.name + "? The employee code will remain reserved.")) {
      end(action, parsed.data);
    }
  }
  return <article>
    <div className="iv-bar">
      <h2>{row.name} · {row.code}</h2>
      <span className="iv-status">{row.status.replaceAll("_", " ")}</span>
    </div>
    <p>{row.company} · {row.position} · Expected joining {displayDate(String(row.expected_joining ?? ""))}</p>
    <div className="iv-bar">
      <Link to={"/hrms/offers?application=" + row.application}>View offer</Link>
      {["details", "invitation", "salary", "history"].map(name =>
        <button key={name} aria-expanded={panel === name} onClick={() => setPanel(panel === name ? "" : name)}>View {name}</button>)}
    </div>
    {panel === "invitation" && <InvitationControls row={row} scope={scope} />}
    {panel === "details" && <>
      <p>{row.offer} · CTC revision {row.revision} · {money(row.annual)} annual</p>
      {row.status === "initiated" && <p>One opening reserved. Use View invitation to manage restricted access.</p>}
      {row.status === "initiated" && can("onboarding.approve") && <fieldset disabled={busy}>
        <legend>Release reservation</legend>
        <label>Decision reason<textarea maxLength={500} value={reason} onChange={e => setReason(e.target.value)} /></label>
        {error && <p role="alert">{error}</p>}
        <div className="iv-bar">
          <button onClick={() => decide("cancel")}>Cancel onboarding</button>
          <button onClick={() => decide("no-show")}>Mark no show</button>
        </div>
      </fieldset>}
    </>}
    {panel === "history" && <>
      <ErrorNote error={history.error} />
      {history.isLoading && <p>Loading history…</p>}
      {history.data?.map(item => <p key={item.created_at}>{displayTimestamp(item.created_at)} · {item.event} {item.reason}</p>)}
    </>}
    {panel === "salary" && <>
      <ErrorNote error={salary.error} />
      {salary.isLoading && <p>Loading salary…</p>}
      {salary.data && <table><caption>Final CTC revision {row.revision}</caption>
        <thead><tr><th>Component</th><th>Monthly</th><th>Annual</th></tr></thead>
        <tbody>{Object.entries(salary.data.annual).map(([name, value]) => <tr key={name}>
          <th>{name.replaceAll("_", " ")}</th><td>{money(salary.data?.monthly[name])}</td><td>{money(value)}</td>
        </tr>)}</tbody></table>}
    </>}
  </article>;
}
