import { useState } from "react";
import { Button, Field, Input, Panel, Select } from "@platform/ui";
import { manualSchema } from "../schemas/attendance";
import type { Day, Run } from "../hooks/useAttendance";

export function ManualAttendance({rows, run}: {rows: Day[]; run: Run}) {
  const [employee,setEmployee] = useState("");
  const [error,setError] = useState("");
  const choices = new Map(rows.map(r => [r.employee, r.code + " · " + r.name]));
  return <Panel title="Manual attendance">
    <p>Enter one continuous interval in company time. This overrides calculated hours and preserves raw punches.</p>
    <form className="stack" onSubmit={e => {
      e.preventDefault();
      const value = manualSchema.safeParse(Object.fromEntries(new FormData(e.currentTarget)));
      if (!value.success) return setError(value.error.issues[0].message);
      setError("");
      if (window.confirm("Apply this manual correction?")) run("manual",value.data);
    }}>
      <div className="grid-form">
        <Field label="Employee"><Select name="employee" required value={employee} onChange={e=>setEmployee(e.target.value)}>
          <option value="">Select employee</option>
          {Array.from(choices, ([id,label]) => <option key={id} value={id}>{label}</option>)}
        </Select></Field>
        <Field label="Day"><Select name="day" required key={employee}>
          {rows.filter(r=>r.employee===employee).map(r=><option key={r.day} value={r.day}>{r.day} · {r.status}</option>)}
        </Select></Field>
        <Field label="Work mode"><Select name="mode"><option>Office</option><option>OD</option><option>WFH</option></Select></Field>
        <Field label="In"><Input name="start" type="time" required/></Field>
        <Field label="Out"><Input name="end" type="time" required/></Field>
        <Field label="Reason"><Input name="reason" maxLength={255} required/></Field>
      </div>
      {error && <p role="alert">{error}</p>}<div><Button type="submit">Apply correction</Button></div>
    </form>
  </Panel>;
}
