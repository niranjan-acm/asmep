import { displayTimestamp } from "@platform/ui";
import { useApplicationHistory } from "../api";
import { ErrorNote } from "../components/common";

export function ApplicationTimeline({ id, scope }: { id: string; scope: string }) {
  const events = useApplicationHistory(scope, id);
  return <div className="iv-box">
    <h3>Application timeline</h3>
    <ErrorNote error={events.error} />
    {events.isLoading && <p>Loading timeline…</p>}
    {events.data?.length === 0 && <p>No recorded events for this application.</p>}
    <ol>{events.data?.map((entry) => <li key={entry.id}>
      {displayTimestamp(entry.created_at)} · {entry.event} · <strong>{entry.stage}</strong>
      <small> · Actor {entry.actor_id}</small>
      {entry.reason && <p>{entry.reason}</p>}
    </li>)}</ol>
  </div>;
}
