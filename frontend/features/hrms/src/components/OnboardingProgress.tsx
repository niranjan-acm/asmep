import { displayDate, displayTimestamp } from "@platform/ui";
import { sections, steps, type Section } from "../schemas/onboardingProfile";
import type { ProfileProgress } from "../types";

export function OnboardingProgress({ progress, current, select }: {
  progress: ProfileProgress; current?: Section; select: (step: Section) => void;
}) {
  const next = steps.find(key => !["completed", "not_applicable", "submitted", "verified"].includes(progress.states[key]?.status ?? ""));
  const state = current && progress.states[current];
  return <section aria-label="Employee information progress">
    <h2>Employee information · {progress.percent}%</h2>
    <progress value={progress.completed} max={progress.total} style={{ width: "100%", accentColor: "#010073" }} />
    <p>{progress.completed} of {progress.total} applicable sections complete</p>
    {state && <p>Last saved {displayTimestamp(state.saved)}</p>}
    {current === "personal" && <p>{progress.company} · {progress.position}<br />Employee code {progress.code} · Joining {displayDate(String(progress.joining ?? ""))}<br />Login email {progress.email}</p>}
    {!current && (next ? <button onClick={() => select(next)}>Continue · {sections[next]}</button>
      : <p>Employee information complete. Joining documents and final submission will follow.</p>)}
  </section>;
}
