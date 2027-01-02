import { useState } from "react";
import { Button, Field, Input, Panel } from "@platform/ui";
import type { Row, Workspace } from "../schemas/compliance";
import { ComplianceTable } from "./ComplianceTable";

export function ComplianceCalendarView({ data, busy, select }: {
  data: Workspace; busy: boolean; select: (op: string, row: Row) => void;
}) {
  const [month, setMonth] = useState(data.today.slice(0, 7));
  const [day, setDay] = useState("");
  const first = new Date((month || data.today.slice(0, 7)) + "-01T00:00:00");
  const length = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
  const rows = data.rows.filter(r => String(r.due).startsWith(day || month));
  return (
    <Panel title="Due dates" actions={<Field label="Month">
      <Input type="month" value={month} onChange={e => { setMonth(e.target.value); setDay(""); }} />
    </Field>}>
      {month && <div style={{ display: "grid", gap: 4, gridTemplateColumns: "repeat(7,minmax(0,1fr))" }}>
        {["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].map(label => <strong key={label}>{label}</strong>)}
        {Array.from({ length }, (_, i) => {
          const date = month + "-" + String(i + 1).padStart(2, "0");
          const count = data.rows.filter(r => r.due === date).length;
          return <Button small key={date} style={{ gridColumn: i ? undefined : first.getDay() + 1 }}
            variant={date === day ? "primary" : "secondary"} onClick={() => setDay(day === date ? "" : date)}>
            {i + 1}{count ? " (" + count + ")" : ""}
          </Button>;
        })}
      </div>}
      <Button onClick={() => { setMonth(""); setDay(""); }}>All dates</Button>
      <ComplianceTable menu="compliance-calendar" data={{ ...data, rows }} select={select} busy={busy} />
    </Panel>
  );
}
