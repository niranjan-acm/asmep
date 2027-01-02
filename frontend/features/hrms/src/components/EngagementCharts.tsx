import { Panel } from "@platform/ui";
import { money } from "../format";
import type { Workspace } from "../schemas/engagement";
import { title } from "./EngagementForm";

export function EngagementCharts({ data }: { data: Workspace }) {
  const groups = [...new Set(data.rows.map(row => String(row.chart)))];
  return <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fit,minmax(min(290px,100%),1fr))" }}>
    {Object.entries(data.cards).map(([key,value]) =>
      <Panel key={key} title={title(key)}>
        <h2>{["budget","actual","balance"].includes(key) ? money(value) : String(value) + (key.endsWith("percent") ? "%" : "")}</h2>
      </Panel>)}
    {groups.map(group => {
      const rows = data.rows.filter(row => row.chart === group);
      const max = Math.max(1,...rows.map(row => Number(row.count)));
      return <Panel key={group} title={group}>
        {rows.map(row => <div key={row.id} style={{ marginBottom: 12 }}>
          {String(row.title)} · {/allocation|expense/i.test(group) ? money(Number(row.count)) : String(row.count)}
          <div style={{ background: "#F5F6F8" }}>
            <div style={{ height: 8, width: Number(row.count)*100/max+"%", background: "#33338F" }} />
          </div>
        </div>)}
      </Panel>;
    })}
  </div>;
}
