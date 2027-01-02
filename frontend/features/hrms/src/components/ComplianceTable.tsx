import { useState } from "react";
import { Button, DataTable, displayTimestamp, Input } from "@platform/ui";
import type { Row, Workspace } from "../schemas/compliance";
import { title } from "./ComplianceForm";

function available(op: string, row: Row, menu: string) {
  const status = String(row.status);
  if (menu === "confidential-posh-workflow") {
    if (["history", "investigate"].includes(op)) return Boolean(row.role) && (op === "history" || status !== "closed");
    if (["appoint", "remove", "close"].includes(op)) return row.role === "chair" && status !== "closed";
    return status !== "closed" || op === "download";
  }
  if (op === "acknowledge") return Boolean(row.opened && !row.acknowledged);
  if (op === "download") return row.attachment !== false && !["draft", "withdrawn", "open"].includes(status);
  if (op === "return") return ["review", "submitted"].includes(status);
  if (op === "withdraw") return ["review", "approved", "published", "draft"].includes(status);
  if (["edit", "deactivate"].includes(op)) return Boolean(row.active);
  const states: Record<string, string[]> = {
    approve: ["review", "proposed"], reject: ["review"], publish: ["approved"], submit: ["open", "returned"],
    verify: ["submitted"], renew: ["verified"], reopen: ["resolved"], assign: ["filed","escalated","reopened","assigned"],
    investigate: ["assigned","investigating","reopened"], resolve: ["assigned","investigating","reopened"],
    decide: ["open"], close: ["decided"], issue: ["draft"], revoke: ["active","proposed"],
    reply: ["issued","assigned","investigating","reopened"], escalate: ["assigned","investigating","reopened"],
    remind: ["open","returned","submitted"], reassign: ["open","returned","submitted"],
  };
  return states[op]?.includes(status) ?? true;
}

function display(value: Row[string]) {
  if (value === true || value === false) return value ? "Yes" : "No";
  if (!value) return value === 0 ? "0" : "";
  const text = String(value);
  return /^\d{4}-\d{2}-\d{2}(T|$)/.test(text) ? displayTimestamp(text) : text;
}

type Props = {
  data: Workspace;
  menu: string;
  select: (op: string, row: Row) => void;
  busy: boolean;
};
export function ComplianceTable({ data, menu, select, busy }: Props) {
  const [filter, setFilter] = useState("");
  const actions = Object.keys(data.commands).filter(op => data.commands[op]?.includes("id"));
  const keys = [...new Set(data.rows.flatMap(row => Object.keys(row)))].filter(key =>
    key !== "id" && data.rows.some(row => display(row[key] ?? null) !== ""));
  const rows = data.rows.filter(row => Object.values(row).some(v => display(v).toLowerCase().includes(filter.toLowerCase())));
  const columns = keys.map(key => ({
    header: title(key),
    render: (row: Row) => <span style={{ overflowWrap: "anywhere", whiteSpace: "pre-wrap" }}>{display(row[key] ?? null)}</span>,
  }));
  if (actions.length) columns.push({
    header: "Actions",
    render: row => <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
      {actions.filter(op => available(op, row, menu)).map(op =>
        <Button small disabled={busy} key={op} onClick={() => select(op, row)}>{title(op)}</Button>)}
    </div>,
  });
  return (
    <>
      <Input type="search" aria-label="Search records" placeholder="Search records" value={filter}
        onChange={e => setFilter(e.target.value)} />
      <DataTable rows={rows} rowKey={row => row.id} columns={columns} />
    </>
  );
}
