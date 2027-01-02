import type { Day } from "../hooks/useAttendance";
import { fmtDuration } from "../format";

export function AttendanceCards({rows}: {rows: Day[]}) {
  const cards = [
    ["Employees", new Set(rows.map(r=>r.employee)).size],
    ["Present days", rows.filter(r=>r.status==="present").length],
    ["Absent days", rows.filter(r=>r.status==="absent").length],
    ["Late arrivals", rows.filter(r=>r.late).length],
    ["Missing punches", rows.filter(r=>r.status==="incomplete").length],
    ["Pending OT (min)", rows.reduce((n,r)=>n+r.overtime-r.approved,0)],
  ] as const;
  return <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(145px,1fr))",gap:12}}>
    {cards.map(([label,value])=><div key={label} style={{background:"#010073",color:"#FFFFFF",padding:16}}>
      <div>{label}</div><strong style={{fontSize:26}}>{value}</strong>
    </div>)}
  </div>;
}

export function AttendanceSummary({rows}: {rows: Day[]}) {
  const count = (status: string) => rows.filter(row => row.status === status).length;
  return <div className="row">
    <b>{count("present")} present</b><span>{count("half_day")} half days</span>
    <span>{count("absent")} absent</span><span>{count("on_leave")} leave</span>
    <span>{count("incomplete")} unmatched</span><span>{rows.filter(r => r.late).length} late</span>
    <span>{fmtDuration(rows.reduce((n,r) => n + r.minutes, 0))} worked</span>
  </div>;
}
