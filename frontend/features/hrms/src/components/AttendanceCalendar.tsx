import { Panel } from "@platform/ui";
import type { Day } from "../hooks/useAttendance";
import { AttendanceSummary } from "./AttendanceSummary";

export function AttendanceCalendar({rows}: {rows: Day[]}) {
  const offset = rows.length ? new Date(rows[0].day + "T00:00:00").getDay() : 0;
  return <Panel title="Monthly calendar"><AttendanceSummary rows={rows}/>
    <div style={{overflowX:"auto"}}>
      <div style={{display:"grid", gridTemplateColumns:"repeat(7, minmax(88px,1fr))", gap:4, marginTop:16}}>
        {["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].map(day => <strong key={day}>{day}</strong>)}
        {rows.map((row,i) => <div key={row.day} style={{gridColumn:i ? undefined : offset + 1,
          background:"#F5F6F8", padding:8, color:"#383838"}}>
          <b>{row.day.slice(-2)}</b><br/>{row.status.replace("_"," ")}
          {row.late && <div>Late</div>}{row.mode && <div>{row.mode}</div>}
        </div>)}
      </div>
    </div>
  </Panel>;
}
