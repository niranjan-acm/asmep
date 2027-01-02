import type { Punch } from "../hooks/useAttendance";

export function PunchHistory({punches, zone}: {punches: Punch[]; zone: string}) {
  let day = "", count = 0;
  return <details><summary>Raw punch history ({punches.length}) · {zone}</summary>
    {punches.map(p => {
      if (p.at.slice(0,10) !== day) { day = p.at.slice(0,10); count = 0; }
      return <p key={p.at}>{day} · {p.at.slice(11,19)} · {count++ % 2 ? "OUT" : "IN"} · {p.source}</p>;
    })}
  </details>;
}
