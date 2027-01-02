import { useState } from "react";
import { Button, DataTable, displayDate, displayTimestamp, Input, Select } from "@platform/ui";
import { money } from "../format";
import type { Row, Workspace } from "../schemas/engagement";
import { title } from "./EngagementForm";

function available(op: string, row: Row, menu: string) {
  const status = String(row.status);
  if (op === "respond" && menu === "surveys-polls") return !row.answered && status === "published";
  if (op === "cancel" && menu === "event-registration") return Boolean(row.joined);
  if (op === "register") return !row.joined;
  if (op === "read_notice") return !row.read && status === "published";
  if (op === "edit" || op === "deactivate") return row.active === true;
  if (op === "feedback") return row.attendance === "present" && !row.score;
  if (op === "download" && row.attachment === false) return false;
  if (op === "publish" && ["events","festival-planning"].includes(menu)) return status === "approved";
  if (op === "approve" && ["rewards-recognition","budget-approval"].includes(menu)) return status === "reviewed";
  const states: Record<string,string[]> = {
    line:["draft"], submit:["draft"], adjust:["draft"], change:["draft"], allocate:["draft"], revise:["active"],
    review:["submitted","pending"], approve:["reviewed","pending","draft","submitted","requested"],
    reject:["submitted","reviewed","pending","requested"], return:["submitted","reviewed"],
    pay:["approved"], publish:["draft"], close:["active","published","approved"], archive:["published"],
    cancel:["approved","published","draft"], question:["draft"], results:["closed"], certificate:["approved"],
    respond:["submitted"], accept:["submitted"], complete:["accepted"], request:["available"],
  };
  return states[op]?.includes(status) ?? true;
}

const currency = ["base","payroll","ceiling","estimate","total","amount","available","balance","approved","actual"];
function display(key: string, value: Row[string] | undefined) {
  if (value === true || value === false) return value ? "Yes" : "No";
  if (Array.isArray(value)) return value.map(q => q.title).join(" · ");
  if (value == null || value === "") return "";
  const text = String(value);
  if (["start", "end", "deadline"].includes(key) && text.includes("T")) {
    return displayDate(text.slice(0, 10)) + " " + text.slice(11, 16);
  }
  if (currency.includes(key)) return money(text);
  if (key === "months") return text.split(",").map(money).join(" · ");
  return /^\d{4}-\d{2}-\d{2}(T|$)/.test(text) ? displayTimestamp(text) : text;
}

type Props = {
  data: Workspace; menu: string; busy: boolean;
  select: (op: string, row: Row) => void;
};
export function EngagementTable({ data, menu, busy, select }: Props) {
  const [search,setSearch] = useState("");
  const [status,setStatus] = useState("");
  const [page,setPage] = useState(0);
  const statuses = [...new Set(data.rows.map(row => row.status).filter(Boolean).map(String))];
  const rows = data.rows.filter(row => (!status || row.status === status) &&
    Object.entries(row).some(([key,v]) => display(key,v).toLowerCase().includes(search.toLowerCase())));
  const pages = Math.max(1, Math.ceil(rows.length/15));
  const current = Math.min(pages-1,page);
  const keys = [...new Set(rows.flatMap(row => Object.keys(row)))].filter(key => key !== "id");
  const actions = Object.keys(data.commands).filter(op => data.commands[op]?.includes("id"));
  const columns = keys.map(key => ({
    header: title(key),
    render: (row: Row) => <span style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{display(key,row[key])}</span>,
  }));
  if (actions.length) columns.splice(1,0,{
    header: "Actions",
    render: row => <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
      {actions.filter(op => available(op,row,menu)).map(op =>
        <Button key={op} small disabled={busy} onClick={() => select(op,row)}>{title(op)}</Button>)}
    </div>,
  });
  return <>
    <div style={{ display: "flex", gap: 8 }}>
      <Input type="search" aria-label="Search records" placeholder="Search records" value={search}
        onChange={e => { setPage(0); setSearch(e.target.value); }} />
      {statuses.length > 0 && <Select aria-label="Status" value={status}
        onChange={e => { setPage(0); setStatus(e.target.value); }}>
        <option value="">All statuses</option>
        {statuses.map(s => <option key={s} value={s}>{title(s)}</option>)}
      </Select>}
    </div>
    <DataTable rows={rows.slice(current*15,current*15+15)} columns={columns} rowKey={row => row.id} />
    {pages > 1 && <p>
      <Button disabled={!current} onClick={() => setPage(current-1)}>Previous</Button>
      {" "}{current+1} / {pages}{" "}
      <Button disabled={current+1 >= pages} onClick={() => setPage(current+1)}>Next</Button>
    </p>}
  </>;
}
