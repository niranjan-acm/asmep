import { useState } from "react";
import { Button, DataTable, displayDate, displayTimestamp, Input, Select } from "@platform/ui";
import { money } from "../format";
import type { Row, Workspace } from "../schemas/exitManagement";
import { title } from "./ExitForm";

function available(op: string, row: Row, menu: string) {
  const status = String(row.status);
  if (menu === "resignation-withdrawal" && op !== "withdraw") return status === "withdrawing";
  if (menu === "exit-checklist" && op === "clear") return status === "submitted";
  if (menu === "settlement-approval" && op === "approve") return status === "verified";
  if (menu === "resignation-approval" && op === "approve") return status === (row.management === "Yes" ? "management" : "hr");
  if (op === "endorse") return row.management === "Yes" && status === "hr";
  if (menu === "resignation-approval" && op === "return" && row.kind !== "resignation") return false;
  const states: Record<string,string[]> = {
    submit:["draft","assigned"], resubmit:["returned"], withdraw:["draft","returned","manager","hr","management","notice"],
    endorse:["hr"], recommend:["manager"], retain:["manager"], reject:["pending","hr","manager","management"],
    return:["manager","hr","management","submitted","draft","reviewed","verified"],
    assign:["pending","assigned"], clear:["assigned"], outstanding:["assigned"], exempt:["pending","assigned","submitted","outstanding"],
    answer:["pending"], review:["submitted","draft"], verify:["reviewed"], match:["pending"], process:["scheduled"],
    accept:["submitted"], approve:["draft","accepted","outstanding","pending"], deactivate:["draft","approved"],
    revise:["draft","approved","returned","verified","reviewed"],
  };
  return states[op]?.includes(status) ?? true;
}

const currency = ["gross","net","recovery","amount","ceiling"];
function display(key: string, value: Row[string] | undefined) {
  if (value === true || value === false) return value ? "Yes" : "No";
  if (Array.isArray(value)) return value.map(q => q.title).join(" · ");
  if (value == null || value === "") return "";
  const text = String(value);
  if (/^\d{4}-\d{2}-\d{2}$/.test(text)) return displayDate(text);
  if (currency.includes(key)) return money(text);
  return /^\d{4}-\d{2}-\d{2}(T|$)/.test(text) ? displayTimestamp(text) : text;
}

type Props = {
  data: Workspace; menu: string; busy: boolean;
  select: (op: string, row: Row) => void;
};
export function ExitTable({ data, menu, busy, select }: Props) {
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
