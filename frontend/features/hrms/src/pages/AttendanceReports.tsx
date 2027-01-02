import { Button, Input, Select } from "@platform/ui";
import { useState } from "react";
import { AttendanceSummary } from "../components/AttendanceSummary";
import { AttendanceRegister } from "./AttendanceRegister";
import type { Day, Run } from "../hooks/useAttendance";

export function AttendanceReports({rows, run, download, locked, preset, departments}: {
  rows:Day[]; run:Run; download?:()=>void; locked:boolean; preset?:string; departments?:Map<string,string>;
}) {
  const [department,setDepartment] = useState("");
  const [term,setTerm] = useState("");
  const [filter,setFilter] = useState("");
  const [day,setDay] = useState("");
  const filtered = rows.filter(r=>(!department || department===departments?.get(r.employee))
    && (!preset || (preset==="late" && r.late) || (preset==="incomplete" && r.status==="incomplete")
      || (preset==="overtime" && r.overtime>0))
    && (!day || day===r.day) && (r.name+" "+r.code).toLowerCase().includes(term.toLowerCase())
    && (!filter || filter===r.status || filter===r.mode || (filter==="late" && r.late)
      || (filter==="early" && r.early>0) || (filter==="overtime" && r.overtime>r.approved)));
  return <>
    <div className="row">
      <Input aria-label="Employee" placeholder="Employee or code" value={term} onChange={e=>setTerm(e.target.value)}/>
      <Input aria-label="Day" type="date" value={day} onChange={e=>setDay(e.target.value)}/>
      {departments && <Select aria-label="Department" value={department} onChange={e=>setDepartment(e.target.value)}>
        <option value="">All departments</option>
        {Array.from(new Set(departments.values())).sort().map(d=><option key={d}>{d}</option>)}
      </Select>}
      {!preset && <Select aria-label="Report" value={filter} onChange={e=>setFilter(e.target.value)}>
        <option value="">All records</option>
        {["present","half_day","absent","on_leave","holiday","weekly_off","incomplete","late","early","overtime","OD","WFH"]
          .map(f=><option key={f} value={f}>{f==="incomplete"?"Missing punch":f.replace("_"," ")}</option>)}
      </Select>}
      {download && <Button onClick={download}>Export full month</Button>}
    </div>
    <AttendanceSummary rows={filtered}/>
    <AttendanceRegister key={JSON.stringify([term,filter,day,department,filtered.length])} rows={filtered} run={run} locked={locked}/>
  </>;
}
