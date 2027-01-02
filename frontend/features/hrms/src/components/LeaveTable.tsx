import { Button, Panel } from "@platform/ui";
import { useState, type ReactNode } from "react";
import type { Row } from "../hooks/useLeave";

export function LeaveTable({title,rows,fields,actions}:{
  title:string; rows:Row[]; fields:string[]; actions?:(row:Row)=>ReactNode;
}) {
  const [offset,setOffset]=useState(0);
  const start=offset<rows.length ? offset : 0;
  return <Panel title={title}>
    {!rows.length ? <p className="empty">No matching records.</p> : <>
    <div style={{overflowX:"auto"}}>
      <table style={{width:"100%",textAlign:"left",borderSpacing:12}}>
        <thead><tr>{fields.map(k=><th key={k} style={{textTransform:"capitalize",whiteSpace:"nowrap"}}>
          {k.replaceAll("_"," ")}</th>)}{actions && <th>Actions</th>}</tr></thead>
        <tbody>{rows.slice(start,start+25).map((r,i)=><tr key={String(r.id ?? i)}>
          {fields.map(k=><td key={k} style={{minWidth:76,overflowWrap:"anywhere"}}>
            {typeof r[k]==="boolean" ? (r[k]?"Yes":"No") : typeof r[k]==="object" && r[k] ? JSON.stringify(r[k]) : String(r[k]??"")}
          </td>)}
          {actions && <td>{actions(r)}</td>}
        </tr>)}</tbody>
      </table>
    </div>
    {rows.length>25 && <div className="row">
      <Button disabled={!start} onClick={()=>setOffset(start-25)}>Previous</Button>
      <span>{start+1} to {Math.min(rows.length,start+25)} of {rows.length}</span>
      <Button disabled={start+25>=rows.length} onClick={()=>setOffset(start+25)}>Next</Button>
    </div>}</>}
  </Panel>;
}
