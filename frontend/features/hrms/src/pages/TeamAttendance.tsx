import { DataTable, Field, Input, PageHeader, Panel, Select, StatusBadge } from "@platform/ui";
import { useState } from "react";
import { Link } from "react-router-dom";
import { ErrorNote } from "../components/common";

import { useRecordedDays } from "../hooks/useAttendance";
import { fmtDuration, fmtTime, todayIso } from "../format";

export function TeamAttendance() {
  const [from, setFrom] = useState(todayIso());
  const [to, setTo] = useState(todayIso());
  const [status, setStatus] = useState("");
  const [late, setLate] = useState(false);
  const rows = useRecordedDays(from, to);
  const [term, setTerm] = useState("");

  return (
    <div className="stack">
      <PageHeader title="Team attendance" subtitle="Punches from the biometric devices and web check-ins." actions={
        <>
          <Field label="From"><Input type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></Field>
          <Field label="To"><Input type="date" value={to} min={from} onChange={(e) => setTo(e.target.value)} /></Field>
          <Field label="Status">
            <Select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">All</option>
              {["present", "half_day", "absent", "incomplete", "on_leave"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
            </Select>
          </Field>
        </>
      } />
      <div className="row">
        <Input aria-label="Employee" placeholder="Employee or code" value={term} onChange={e=>setTerm(e.target.value)}/>
        <label><input type="checkbox" checked={late} onChange={e => setLate(e.target.checked)}/> Late only</label>
        <Link to="/hrms/regularization-approval">Review corrections</Link>
      </div>
      <ErrorNote error={rows.error}/>
      <Panel flush>
        <DataTable
          rows={(rows.data ?? []).filter(r => (!late || r.is_late) && (!status || r.status === status)
            && (r.employee_name+" "+r.employee_code).toLowerCase().includes(term.toLowerCase()))} rowKey={(r) => r.id}
          empty={<p className="empty">No attendance found for these dates.</p>}
          columns={[
            { header: "Date", render: (r) => r.date },
            { header: "Employee", render: (r) => <span><b>{r.employee_name}</b> <span className="muted">{r.employee_code}</span></span> },
            { header: "In", render: (r) => fmtTime(r.check_in) },
            { header: "Out", render: (r) => fmtTime(r.check_out) },
            { header: "Worked", render: (r) => fmtDuration(r.work_minutes) },
            { header: "Status", render: (r) => <span className="row"><StatusBadge status={r.status} />{r.is_late && <StatusBadge status="late" />}</span> },
          ]}
        />
      </Panel>
    </div>
  );
}
