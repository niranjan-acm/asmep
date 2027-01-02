import { Button, DataTable, Input, displayDate, displayTimestamp } from "@platform/ui";
import { useState } from "react";
import type { Row } from "../schemas/payroll";
import { inputs, masters, salaries } from "./PayrollForm";

function cell(value: unknown): string {
  if (Array.isArray(value)) return value.map(cell).join(" · ") || "None";
  if (value && typeof value==="object") return Object.entries(value).map(([k,v])=>displayDate(k.replaceAll("_"," "))+" "+cell(v)).join(", ");
  const text=String(value ?? "");
  if (/^\d{4}-\d{2}-\d{2}T/.test(text)) return displayTimestamp(text);
  return displayDate(text);
}

export function PayrollTable({rows,menu,approve,send}:{rows:Row[];menu:string;approve?:boolean;send:(data:Row)=>void}) {
  const [term,search]=useState("");
  const keys=[...new Set(rows.flatMap(r=>Object.keys(r)))].filter(k=>k!=="id");
  const columns=keys.map(k=>({header:k.replaceAll("_"," ").replace(/^./,s=>s.toUpperCase()),render:(r:Row)=>
    k==="breakdown" || k==="components" ? <details><summary>Details</summary>{cell(r[k])}</details> : <span>{cell(r[k])}</span>}));
  const kind=masters.includes(menu)?"rule":salaries.includes(menu)?"salary":inputs.includes(menu)?"input":"";
  if(approve && kind) columns.push({header:"Review",render:r=>r.status==="pending" ? <div>
    <Button small onClick={()=>send({op:"approve_"+kind,id:r.id})}>Approve</Button>
    <Button small onClick={()=>send({op:"reject_"+kind,id:r.id})}>Reject</Button>
  </div>:<span/>});
  if(approve && menu==="payment-reconciliation") columns.push({header:"Confirm",render:r=>r.status==="prepared" ?
    <form onSubmit={e=>{e.preventDefault();send({op:"match",id:r.id,...Object.fromEntries(new FormData(e.currentTarget))});}}>
      <Input aria-label="Bank reference" placeholder="Bank reference" required name="reference"/>
      <Input aria-label="Amount received" placeholder="Amount" type="number" min="0.01" step="0.01" required name="amount"/>
      <Button small type="submit">Match</Button>
    </form>:<span/>});
  return <div className="stack">
    <Input aria-label="Search records" placeholder="Search records" value={term} onChange={e=>search(e.target.value)}/>
    <DataTable rows={rows.filter(row=>cell(row).toLowerCase().includes(term.toLowerCase()))}
      rowKey={row=>String(row.id ?? rows.indexOf(row))} columns={columns}/>
  </div>;
}
