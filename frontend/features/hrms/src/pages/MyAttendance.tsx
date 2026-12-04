import { post } from "@platform/api-client";
import { Button, DataTable, Field, Input, Notice, PageHeader, Panel, StatusBadge, Textarea } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, NeedsProfile, useAccess } from "../components/common";
import { fmtDate, fmtDuration, fmtTime, localInput, localToIso, monthRange, thisMonth } from "../format";
import type { Attendance, Regularization } from "../types";

export function MyAttendance() {
  const { employee } = useAccess();
  const [month, setMonth] = useState(thisMonth());
  const { from, to } = monthRange(month);
  const rows = useList<Attendance>("attendance", { employee: employee?.id, date_from: from, date_to: to }, !!employee);
  const fixes = useList<Regularization>("attendance-regularizations", {}, !!employee);

  const [date, setDate] = useState("");
  const [inT, setInT] = useState("09:00");
  const [outT, setOutT] = useState("18:00");
  const [reason, setReason] = useState("");
  const [sent, setSent] = useState(false);
  const request = useAction((v: object) => post(`${HR}/attendance-regularizations/`, v), ["attendance-regularizations"]);

  function submit(e: FormEvent) {
    e.preventDefault();
    setSent(false);
    request.mutate(
      { date, requested_check_in: localToIso(localInput(date, inT)), requested_check_out: localToIso(localInput(date, outT)), reason },
      { onSuccess: () => { setSent(true); setDate(""); setReason(""); } },
    );
  }

  return (
    <div className="stack">
      <PageHeader title="Attendance" subtitle="Your punches from the biometric device or web check-in." actions={
        <Field label="Month"><Input type="month" value={month} max={thisMonth()} onChange={(e) => setMonth(e.target.value)} /></Field>
      } />
      <NeedsProfile>
        <Panel flush>
          <DataTable
            rows={rows.data ?? []} rowKey={(r) => r.id}
            empty={<p className="empty">No attendance recorded for this month.</p>}
            columns={[
              { header: "Date", render: (r) => fmtDate(r.date) },
              { header: "In", render: (r) => fmtTime(r.check_in) },
              { header: "Out", render: (r) => fmtTime(r.check_out) },
              { header: "Worked", render: (r) => fmtDuration(r.work_minutes) },
              { header: "Status", render: (r) => <span className="row"><StatusBadge status={r.status} />{r.is_late && <StatusBadge status="late" />}{r.is_regularized && <span className="muted">corrected</span>}</span> },
              { header: "", render: (r) => ["incomplete", "absent"].includes(r.status) && !r.is_regularized && <Button small onClick={() => setDate(r.date)}>Fix this day</Button> },
            ]}
          />
        </Panel>

        <div className="grid-2">
          <Panel title="Request an attendance correction">
            <form className="stack" onSubmit={submit}>
              <ErrorNote error={request.error} />
              {sent && <Notice tone="ok">Correction sent to your manager.</Notice>}
              <div className="grid-form">
                <Field label="Date"><Input type="date" value={date} max={new Date().toLocaleDateString("en-CA")} onChange={(e) => setDate(e.target.value)} required /></Field>
                <Field label="Check in"><Input type="time" value={inT} onChange={(e) => setInT(e.target.value)} required /></Field>
                <Field label="Check out"><Input type="time" value={outT} onChange={(e) => setOutT(e.target.value)} required /></Field>
              </div>
              <Field label="Reason"><Textarea value={reason} onChange={(e) => setReason(e.target.value)} required /></Field>
              <div><Button variant="primary" type="submit" disabled={request.isPending}>Send correction</Button></div>
            </form>
          </Panel>
          <Panel title="My corrections" flush>
            <DataTable
              rows={fixes.data ?? []} rowKey={(r) => r.id}
              empty={<p className="empty">No corrections requested.</p>}
              columns={[
                { header: "Date", render: (r) => fmtDate(r.date) },
                { header: "Times", render: (r) => `${fmtTime(r.requested_check_in)} – ${fmtTime(r.requested_check_out)}` },
                { header: "Status", render: (r) => <StatusBadge status={r.status} /> },
              ]}
            />
          </Panel>
        </div>
      </NeedsProfile>
    </div>
  );
}
