import { post } from "@platform/api-client";
import { DataTable, PageHeader, Panel, Tabs } from "@platform/ui";
import { useState } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import { Decision } from "../components/Decision";
import { fmtDate, fmtRange, fmtTime } from "../format";
import type { LeaveRequest, Regularization } from "../types";

export function Approvals({ attendanceOnly = false }: { attendanceOnly?: boolean }) {
  const { employee, me, can } = useAccess();
  const team = ["manager","department_head"].includes(me?.user.role ?? "");
  const leaveAccess = !attendanceOnly && (team || can("leave.approve"));
  const attendanceAccess = team || can("attendance.approve");
  const [tab, setTab] = useState<"leave" | "attendance">(leaveAccess ? "leave" : "attendance");
  const leave = useList<LeaveRequest>("leave-requests", { status: "pending" }, leaveAccess);
  const fixes = useList<Regularization>("attendance-regularizations", { status: "pending" }, attendanceAccess);
  const decideLeave = useAction(
    (v: { id: string; approve: boolean; note: string }) => post(`${HR}/leave-requests/${v.id}/${v.approve ? "approve" : "reject"}/`, { note: v.note }),
    ["leave-requests", "leave-balances", "attendance"],
  );
  const decideFix = useAction(
    (v: { id: string; approve: boolean; note: string }) => post(`${HR}/attendance-regularizations/${v.id}/${v.approve ? "approve" : "reject"}/`, { note: v.note }),
    ["attendance-regularizations", "attendance"],
  );
  const own = (id: string) => id === employee?.id;
  const waiting = <span className="muted">Needs another approver</span>;

  return (
    <div className="stack">
      <PageHeader title={attendanceOnly ? "Regularization Approval" : "Approvals"} subtitle="Requests from your team that are waiting for a decision." />
      {leaveAccess && attendanceAccess && <Tabs value={tab} onChange={setTab} items={[
        { value: "leave", label: `Leave (${leave.data?.length ?? 0})` },
        { value: "attendance", label: `Attendance corrections (${fixes.data?.length ?? 0})` },
      ]} />}
      <ErrorNote error={decideLeave.error ?? decideFix.error ?? (tab === "leave" ? leave.error : fixes.error)} />
      {tab === "leave" ? (
        <Panel flush>
          <DataTable
            rows={leave.data ?? []} rowKey={(r) => r.id}
            empty={<p className="empty">No leave requests are waiting. You are all caught up.</p>}
            columns={[
              { header: "Employee", render: (r) => <b>{r.employee_name}</b> },
              { header: "Dates", render: (r) => fmtRange(r.start_date, r.end_date) },
              { header: "Type", render: (r) => r.leave_type_name },
              { header: "Days", numeric: true, render: (r) => r.days },
              { header: "Reason", render: (r) => r.reason || "—" },
              { header: "", render: (r) => own(r.employee) ? waiting : <Decision busy={decideLeave.isPending} onDecide={(approve, note) => decideLeave.mutate({ id: r.id, approve, note })} /> },
            ]}
          />
        </Panel>
      ) : (
        <Panel flush>
          <DataTable
            rows={fixes.data ?? []} rowKey={(r) => r.id}
            empty={<p className="empty">No attendance corrections are waiting.</p>}
            columns={[
              { header: "Employee", render: (r) => <b>{r.employee_name}</b> },
              { header: "Date", render: (r) => fmtDate(r.date) },
              { header: "Requested", render: (r) => `${fmtTime(r.requested_check_in)} – ${fmtTime(r.requested_check_out)}` },
              { header: "Reason", render: (r) => r.reason },
              { header: "", render: (r) => own(r.employee) ? waiting : <Decision busy={decideFix.isPending} onDecide={(approve, note) => decideFix.mutate({ id: r.id, approve, note })} /> },
            ]}
          />
        </Panel>
      )}
    </div>
  );
}
