import { Field, Input, Notice, PageHeader, Select } from "@platform/ui";
import { useState } from "react";
import { AttendanceCards } from "../components/AttendanceSummary";
import { thisMonth } from "../format";
import { ErrorNote, useAccess } from "../components/common";
import { useDashboard, useDepartments, useReportDays, type Run } from "../hooks/useAttendance";
import { AttendanceReports } from "./AttendanceReports";
import { AttendanceImport } from "./AttendanceImport";
import { AttendancePolicy } from "./AttendancePolicy";
import { AttendanceFinalization } from "./AttendanceFinalization";
import { ManualAttendance } from "./ManualAttendance";

type Section = "Attendance Dashboard" | "Attendance Register" | "Attendance Policy" | "Manual Attendance" | "Attendance Import" | "Monthly Finalization" | "Attendance Reports" | "Late Coming" | "Missing Punch" | "Overtime Management";

export function AttendanceDashboard({section}: {section: Section}) {
  const {isHr} = useAccess();
  const [month,setMonth] = useState(thisMonth());
  const [company,setCompany] = useState("");
  const {query, save, download} = useDashboard(company,month,isHr);
  const scoped = useReportDays(month,!isHr);
  const register = section==="Attendance Dashboard" || section==="Attendance Register" || section==="Attendance Reports";
  const preset = section==="Late Coming" ? "late" : section==="Missing Punch" ? "incomplete"
    : section==="Overtime Management" ? "overtime" : undefined;
  const departments = useDepartments(company,isHr && (register || !!preset));
  const data = query.data;
  const run: Run = (op,data)=>save.mutate({op,data});
  function reset() { save.reset(); download.reset(); }
  return <div className="stack">
    <PageHeader title={section} subtitle={isHr ? "Select a company and month to review attendance."
      : "Recorded attendance within your access scope."}/>
    <div className="row">
      {isHr && <Field label="Company"><Select disabled={save.isPending} value={company} onChange={e=>{reset();setCompany(e.target.value);}}>
        <option value="">Choose a company</option>
        {data?.companies.map(c=><option key={c.id} value={c.id}>{c.name} · {c.timezone}</option>)}
      </Select></Field>}
      <Field label="Month"><Input type="month" disabled={save.isPending} value={month}
        onChange={e=>{if(e.target.value){reset();setMonth(e.target.value);}}}/></Field>
    </div>
    <ErrorNote error={query.error || save.error || download.error || scoped.error}/>
    {(query.isLoading || scoped.isLoading) && <p>Loading attendance…</p>}
    {isHr && departments.error && <p>Department filter unavailable. Other filters remain available.</p>}
    {!isHr && scoped.isSuccess && <AttendanceReports key={section+month} rows={scoped.days}
      locked run={()=>{}} preset={preset}/>}
    {save.data && <Notice tone="ok">{"created" in save.data ?
      save.data.created+" punches imported, "+save.data.duplicates+" duplicates skipped." : "Saved."}</Notice>}
    {isHr && company && data?.rows && <fieldset key={section+company+month} disabled={save.isPending} className="stack" style={{border:0,minWidth:0,padding:0}}>
      <legend>{data.locked ? "Locked" : "Open"} · {month}</legend>
      {section==="Attendance Dashboard" && <AttendanceCards rows={data.rows}/>}
      {(register || preset) && <AttendanceReports rows={data.rows} run={run} preset={preset}
        departments={departments.data} locked={data.locked || preset!=="overtime"}
        download={register ? ()=>download.mutate() : undefined}/>}
      {section==="Attendance Policy" && <AttendancePolicy data={data} run={run}/>}
      {section==="Manual Attendance" && !data.locked && <ManualAttendance rows={data.rows} run={run}/>}
      {section==="Manual Attendance" && data.locked && <p>Reopen the month before changing records.</p>}
      {section==="Attendance Import" && <AttendanceImport run={run}/>}
      {section==="Monthly Finalization" && <AttendanceFinalization locked={data.locked} run={run} month={month}/>}
    </fieldset>}
  </div>;
}
