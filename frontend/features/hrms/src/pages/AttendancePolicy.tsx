import { useState } from "react";
import { Button, Field, Input, Panel, Select } from "@platform/ui";
import { policySchema } from "../schemas/attendance";
import type { Dashboard, Run } from "../hooks/useAttendance";

export function AttendancePolicy({data, run}: {data: Dashboard; run: Run}) {
  const [error, setError] = useState("");
  return <Panel title="Schedule a policy">
    <p>Location rules take priority. Choose a future date in company time. No shift is required.</p>
    <form className="stack" onSubmit={e => {
      e.preventDefault();
      const result = policySchema.safeParse(Object.fromEntries(new FormData(e.currentTarget)));
      if (!result.success) return setError(result.error.issues[0].message);
      setError("");
      if (window.confirm("Activate this policy on the selected date?")) run("policy", result.data);
    }}>
      <div className="grid-form">
        <Field label="Location"><Select name="location"><option value="">Company default</option>
          {data.locations.map(l => <option key={l.id} value={l.id}>{l.name}</option>)}
        </Select></Field>
        <Field label="Effective date"><Input type="date" name="effective" required/></Field>
        <Field label="Office start"><Input type="time" name="start" defaultValue="09:30" required/></Field>
        <Field label="Office end"><Input type="time" name="end" defaultValue="18:30" required/></Field>
        {([["full","Full day (min)",480],["half","Half day (min)",240],
          ["grace","Grace (min)",15],["window","Correction window (days)",7]] as const).map(([name,label,value]) =>
          <Field label={label} key={name}><Input name={name} type="number" min={0} defaultValue={value} required/></Field>)}
      </div>
      {error && <p role="alert">{error}</p>}<div><Button type="submit">Schedule policy</Button></div>
    </form>
    <h3>Policy history</h3>
    {data.policies.map(p => <p key={p.effective + p.location_id}>
      {p.effective} · {p.location_id ? data.locations.find(l => l.id === p.location_id)?.name ?? "Inactive site" : "Company"}
      {" · "}{p.start.slice(0,5)} to {p.end.slice(0,5)} · Full {p.full} / Half {p.half} min · Grace {p.grace} min · Corrections {p.window} days
    </p>)}
  </Panel>;
}
