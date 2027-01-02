import { post } from "@platform/api-client";
import { Link } from "react-router-dom";
import { BalanceRuler, Button, Check, DataTable, Field, Input, Loading, Notice, PageHeader, Panel, Select, StatusBadge, Textarea } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, NeedsProfile, useAccess } from "../components/common";
import { fmtRange, todayIso } from "../format";
import type { LeaveBalance, LeaveRequest, LeaveType } from "../types";

export function MyLeave() {
  const { employee } = useAccess();
  const year = new Date().getFullYear();
  const enabled = !!employee;
  const types = useList<LeaveType>("leave-types", { is_active: true });
  const balances = useList<LeaveBalance>("leave-balances", { employee: employee?.id, year }, enabled);
  const requests = useList<LeaveRequest>("leave-requests", { mine: true }, enabled);

  const [leaveType, setLeaveType] = useState("");
  const [start, setStart] = useState(todayIso());
  const [end, setEnd] = useState(todayIso());
  const [half, setHalf] = useState(false);
  const [reason, setReason] = useState("");
  const [done, setDone] = useState(false);

  const apply = useAction(
    (v: object) => post(`${HR}/leave-requests/`, v), ["leave-requests", "leave-balances"],
  );
  const cancel = useAction((id: string) => post(`${HR}/leave-requests/${id}/cancel/`), ["leave-requests", "leave-balances", "attendance"]);

  const selected = types.data?.find((t) => t.id === leaveType);
  const canHalf = !!selected?.allow_half_day && start === end;

  function submit(e: FormEvent) {
    e.preventDefault();
    setDone(false);
    apply.mutate(
      { leave_type: leaveType, start_date: start, end_date: end, is_half_day: half && canHalf, reason },
      { onSuccess: () => { setDone(true); setReason(""); } },
    );
  }

  return (
    <div className="stack">
      <PageHeader title="My Leave" subtitle="Quick requests and personal balances." />
      <Link to="/hrms/leave-application">Apply with day selection, preview and documents</Link>
      <NeedsProfile>
        <div className="grid-2">
          <Panel title="Apply for leave">
            <form className="stack" onSubmit={submit}>
              <ErrorNote error={apply.error} />
              {done && <Notice tone="ok">Leave request sent to your manager.</Notice>}
              <Field label="Leave type">
                <Select value={leaveType} onChange={(e) => setLeaveType(e.target.value)} required>
                  <option value="">Select a type…</option>
                  {types.data?.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
                </Select>
              </Field>
              <div className="grid-form">
                <Field label="From"><Input type="date" value={start} onChange={(e) => { setStart(e.target.value); if (e.target.value > end) setEnd(e.target.value); }} required /></Field>
                <Field label="To"><Input type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} required /></Field>
              </div>
              <Check label="First half only" checked={half && canHalf} disabled={!canHalf} onChange={(e) => setHalf(e.target.checked)} />
              <Field label="Reason" hint="Optional"><Textarea value={reason} onChange={(e) => setReason(e.target.value)} /></Field>
              <div><Button variant="primary" type="submit" disabled={apply.isPending}>{apply.isPending ? "Sending…" : "Apply for leave"}</Button></div>
            </form>
          </Panel>

          <Panel title={`Balance, ${year}`}>
            {balances.isLoading ? <Loading /> : (
              <div className="stack">
                {balances.data?.map((b) => (
                  <BalanceRuler key={b.id} label={b.leave_type_name} total={Number(b.allocated) + Number(b.carried_forward)} used={Number(b.used)} pending={Number(b.pending)} />
                ))}
                {balances.data?.length === 0 && <p className="muted">No balances allocated yet.</p>}
              </div>
            )}
          </Panel>
        </div>

        <Panel title="My requests" flush>
          <ErrorNote error={cancel.error} />
          <DataTable
            rows={requests.data ?? []}
            rowKey={(r) => r.id}
            empty={<p className="empty">You have not requested any leave yet.</p>}
            columns={[
              { header: "Dates", render: (r) => fmtRange(r.start_date, r.end_date) },
              { header: "Type", render: (r) => r.leave_type_name },
              { header: "Days", numeric: true, render: (r) => r.days },
              { header: "Status", render: (r) => <StatusBadge status={r.status} /> },
              { header: "Manager's note", render: (r) => r.decision_note || "—" },
              {
                header: "", render: (r) => (r.status === "pending" || (r.status === "approved" && r.start_date > todayIso())) && (
                  <Button small variant="danger" disabled={cancel.isPending} onClick={() => cancel.mutate(r.id)}>Cancel</Button>
                ),
              },
            ]}
          />
        </Panel>
      </NeedsProfile>
    </div>
  );
}
