import { Button, Field, Input, Panel } from "@platform/ui";
import type { Run } from "../hooks/useAttendance";

export function AttendanceFinalization({run,month,locked}: {run: Run; month: string; locked: boolean}) {
  const action = locked ? "Reopen" : "Lock";
  return <Panel title={action + " " + month}>
    <p>Review absences, leave, pending requests, missing punches and overtime before closing. Published payroll prevents reopening.</p>
    <form className="stack" onSubmit={e=>{
      e.preventDefault();
      const data = new FormData(e.currentTarget);
      if (window.confirm(action + " this company month?")) run("period",{
        month:month+"-01", locked:!locked, reason:data.get("reason"), reconciled:data.has("confirmed"),
      });
    }}>
      {!locked && <label><input type="checkbox" name="confirmed" required/> I reconciled attendance and leave.</label>}
      <Field label="Reason"><Input name="reason" required maxLength={255}/></Field>
      <div><Button type="submit">{action} month</Button></div>
    </form>
  </Panel>;
}
