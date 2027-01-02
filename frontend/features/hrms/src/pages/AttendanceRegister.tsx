import { Button, Panel } from "@platform/ui";
import { useState } from "react";
import type { Day, Run } from "../hooks/useAttendance";

export function AttendanceRegister({rows,run,locked}: {rows:Day[];run:Run;locked:boolean}) {
  const [page,setPage] = useState(0);
  const start = page*50;
  return <Panel title="Attendance register">
    <div style={{overflowX:"auto"}}>
      <table style={{width:"100%", textAlign:"left", whiteSpace:"nowrap", borderSpacing:10}}>
        <thead><tr>{["Date","Employee","Status","In","Out","Work (min)","Break","Early","OT (min)","Decision"]
          .map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.slice(start,start+50).map(r=><tr key={r.employee+r.day}>
          <td>{r.day}</td><td>{r.code} · {r.name}</td>
          <td>{r.status.replace("_"," ")} {r.mode} {r.late && "Late"}</td>
          <td>{r.in}</td><td>{r.out}</td><td>{r.minutes}</td><td>{r.breaks}</td><td>{r.early}</td><td>{r.overtime}</td>
          <td>{r.approved>0 ? "Approved" : r.overtime>0 && locked ? "Pending" : r.overtime>0 && [true,false].map(approve=>
            <Button small key={String(approve)} onClick={()=>run("overtime",{
              employee:r.employee,day:r.day,minutes:r.overtime,approve,
            })}>{approve?"Approve":"Reject"}</Button>)}</td>
        </tr>)}</tbody>
      </table>
    </div>
    {!rows.length && <p className="empty">No matching attendance records.</p>}
    <div className="row">
      <Button small disabled={!page} onClick={()=>setPage(page-1)}>Previous</Button>
      <span>{rows.length ? start+1 : 0} to {Math.min(start+50,rows.length)} of {rows.length}</span>
      <Button small disabled={start+50>=rows.length} onClick={()=>setPage(page+1)}>Next</Button>
    </div>
  </Panel>;
}
