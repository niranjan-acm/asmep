import { Panel } from "@platform/ui";
import type { Workspace } from "../schemas/exitManagement";
import { title } from "./ExitForm";

export function ExitCharts({ data }: { data: Workspace }) {
  return <Panel title="Exit overview">
    {Object.entries(data.cards).map(([key, count]) =>
      <div key={key} style={{ display: "grid", gap: 8, gridTemplateColumns: "minmax(10em,1fr) 2fr 4em" }}>
        <span>{title(key)}</span>
        <progress value={Number(count)} max={data.rows.length || 1} aria-label={title(key)} />
        <strong>{count}</strong>
      </div>)}
  </Panel>;
}
