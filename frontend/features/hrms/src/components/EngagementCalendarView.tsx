import { useState } from "react";
import { Button, Input, Panel } from "@platform/ui";
import type { Workspace } from "../schemas/engagement";
import { EngagementTable } from "./EngagementTable";

export function EngagementCalendarView({ data }: { data: Workspace }) {
  const [month, setMonth] = useState(data.today.slice(0,7));
  const [selected, setSelected] = useState("");
  const first = new Date((month || data.today.slice(0,7)) + "-01T00:00:00");
  const length = new Date(first.getFullYear(),first.getMonth()+1,0).getDate();
  const onDay = (day: string) => data.rows.filter(row =>
    String(row.start).slice(0,10) <= day && String(row.end).slice(0,10) >= day);
  return <Panel title="Event dates" actions={<Input type="month" value={month} aria-label="Month"
    onChange={e => { setSelected(""); setMonth(e.target.value); }} />}>
    {month && <div style={{ display: "grid", gap: 4, gridTemplateColumns: "repeat(7,minmax(0,1fr))" }}>
      {["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].map(day => <strong key={day}>{day}</strong>)}
      {Array.from({ length },(_,i) => {
        const day = month + "-" + String(i+1).padStart(2,"0");
        const events = onDay(day);
        return <Button key={day} small onClick={() => setSelected(selected === day ? "" : day)}
          style={{ gridColumn: i ? undefined : first.getDay()+1, minHeight: 46, whiteSpace: "normal" }}
          title={events.map(row => row.title).join(", ")} variant={selected === day ? "primary" : "secondary"}>
          {i+1} {events.length ? "(" + events.length + ")" : ""}
        </Button>;
      })}
    </div>}
    <EngagementTable menu="engagement-calendar" busy={false} select={() => undefined}
      data={{ ...data, rows: selected ? onDay(selected) : data.rows.filter(row => !month ||
        (String(row.start).slice(0,7) <= month && String(row.end).slice(0,7) >= month)) }} />
  </Panel>;
}
