import { localDay } from "@platform/ui";
import { post } from "@platform/api-client";
import { useSearchParams } from "react-router-dom";
import { AttendanceCalendar } from "../components/AttendanceCalendar";
import { PunchHistory } from "../components/PunchHistory";
import { useCalendar } from "../hooks/useAttendance";
import { Button, DataTable, Field, Input, Notice, PageHeader, Panel, StatusBadge, Textarea } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, NeedsProfile, useAccess } from "../components/common";
import { fmtDate, fmtDuration, fmtTime, localInput, localToIso, monthRange, thisMonth } from "../format";
import type { Attendance, Regularization } from "../types";

export function MyAttendance({section = "calendar"}: {section?: "calendar" | "correction" | "punch"}) {
  const { employee } = useAccess();
  const [params] = useSearchParams();
  const correction = section === "correction";
  const mobile = section === "punch";
  const [month, setMonth] = useState(thisMonth());
  const calendar = useCalendar(month, !!employee && !correction);
  const punch = useAction(() => post(HR + "/attendance/punch/"), ["attendance"]);
  const { from, to } = monthRange(month);
  const rows = useList<Attendance>("attendance", { employee: employee?.id, date_from: from, date_to: to }, !!employee);
  const fixes = useList<Regularization>("attendance-regularizations", {}, !!employee && correction);

  const [date, setDate] = useState(params.get("date") ?? "");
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
      <PageHeader title={correction ? "Regularization" : mobile ? "Mobile Punch" : "My Attendance"}
        subtitle={correction ? "Request changes to your recorded hours." : "Your punches from the biometric device or web check-in."} actions={!correction &&
        <Field label="Month"><Input type="month" value={month} max={thisMonth()} onChange={(e) => setMonth(e.target.value || thisMonth())} /></Field>
      } />
      <NeedsProfile>
        {mobile && <Panel title="Record attendance"><div className="row">
          <Button variant="primary" disabled={punch.isPending} onClick={() => punch.mutate(undefined)}>
            Record current punch
          </Button>
          <span>Alternate IN and OUT. Time between pairs is excluded.</span>
        </div>
        <ErrorNote error={punch.error || calendar.error}/>
        {punch.isSuccess && <Notice tone="ok">Punch recorded.</Notice>}
        </Panel>}
        <ErrorNote error={correction ? fixes.error : calendar.error || rows.error}/>
        {!correction && calendar.data && <>
          {!mobile && <AttendanceCalendar rows={calendar.data.rows}/>}
          <PunchHistory punches={calendar.data.punches} zone={calendar.data.timezone}/>
        </>}
        {!correction && <Panel flush>
          <DataTable
            rows={rows.data ?? []} rowKey={(r) => r.id}
            empty={<p className="empty">No attendance recorded for this month.</p>}
            columns={[
              { header: "Date", render: (r) => fmtDate(r.date) },
              { header: "In", render: (r) => fmtTime(r.check_in) },
              { header: "Out", render: (r) => fmtTime(r.check_out) },
              { header: "Worked", render: (r) => fmtDuration(r.work_minutes) },
              { header: "Status", render: (r) => <span className="row"><StatusBadge status={r.status} />{r.is_late && <StatusBadge status="late" />}{r.is_regularized && <span className="muted">corrected</span>}</span> },
              { header: "", render: (r) => ["incomplete", "absent"].includes(r.status) && !r.is_regularized &&
                <a href={"/hrms/regularization?date=" + r.date}>Fix this day</a> },
            ]}
          />
        </Panel>}

        {correction && <div className="grid-2">
          <Panel title="Request an attendance correction">
            <form className="stack" onSubmit={submit}>
              <ErrorNote error={request.error} />
              {sent && <Notice tone="ok">Correction sent to your manager.</Notice>}
              <div className="grid-form">
                <Field label="Date"><Input type="date" value={date} max={localDay()} onChange={(e) => setDate(e.target.value)} required /></Field>
                <Field label="Check in"><Input type="time" value={inT} onChange={(e) => setInT(e.target.value)} required /></Field>
                <Field label="Check out"><Input type="time" value={outT} onChange={(e) => setOutT(e.target.value)} required /></Field>
              </div>
              <Field label="Reason"><Textarea value={reason} onChange={(e) => setReason(e.target.value)} required /></Field>
              <div><Button variant="primary" type="submit" disabled={request.isPending}>Send correction</Button></div>
            </form>
          </Panel>
          <Panel title="My corrections" flush>
            <DataTable
              rows={(fixes.data ?? []).filter(r => r.employee === employee?.id)} rowKey={(r) => r.id}
              empty={<p className="empty">No corrections requested.</p>}
              columns={[
                { header: "Date", render: (r) => fmtDate(r.date) },
                { header: "Times", render: (r) => `${fmtTime(r.requested_check_in)} – ${fmtTime(r.requested_check_out)}` },
                { header: "Status", render: (r) => <StatusBadge status={r.status} /> },
              ]}
            />
          </Panel>
        </div>}
      </NeedsProfile>
    </div>
  );
}
