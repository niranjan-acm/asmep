import { displayDate } from "@platform/ui";
import { post } from "@platform/api-client";
import { BalanceRuler, Button, Loading, PageHeader, Panel, StatusBadge } from "@platform/ui";
import { Link } from "react-router-dom";

import { HR, useAction, useList } from "../api";
import { ErrorNote, NeedsProfile, useAccess } from "../components/common";
import { fmtDuration, fmtTime, todayIso } from "../format";
import type { Attendance, LeaveBalance, LeaveRequest, Regularization } from "../types";

export function Overview() {
  const { me, employee, isApprover } = useAccess();
  const year = new Date().getFullYear();
  const today = todayIso();
  const enabled = !!employee;
  const att = useList<Attendance>("attendance", { employee: employee?.id, date_from: today, date_to: today }, enabled);
  const balances = useList<LeaveBalance>("leave-balances", { employee: employee?.id, year }, enabled);
  const pendingLeave = useList<LeaveRequest>("leave-requests", { status: "pending" }, isApprover);
  const pendingFix = useList<Regularization>("attendance-regularizations", { status: "pending" }, isApprover);
  const punch = useAction(() => post(`${HR}/attendance/punch/`), ["attendance"]);

  const todayRow = att.data?.[0];
  const waiting = (pendingLeave.data ?? []).filter((r) => r.employee !== employee?.id).length +
    (pendingFix.data ?? []).filter((r) => r.employee !== employee?.id).length;

  return (
    <div className="stack">
      <PageHeader
        title={`Hello, ${employee?.first_name ?? me?.user.username}`}
        subtitle={displayDate(new Date().toLocaleDateString("en-CA"))}
      />
      <NeedsProfile>
        <div className="grid-2">
          <Panel title="Today's attendance">
            <div className="stack">
              {att.isLoading ? <Loading /> : todayRow ? (
                <div className="row">
                  <StatusBadge status={todayRow.status} />
                  <span>In <b>{fmtTime(todayRow.check_in)}</b></span>
                  <span>Out <b>{fmtTime(todayRow.check_out)}</b></span>
                  {todayRow.work_minutes > 0 && <span className="muted">{fmtDuration(todayRow.work_minutes)}</span>}
                </div>
              ) : <p className="muted">No punch recorded yet today.</p>}
              <ErrorNote error={punch.error} />
              <div className="row">
                <Button variant="primary" disabled={punch.isPending} onClick={() => punch.mutate(undefined)}>
                  {todayRow && !todayRow.check_out ? "Check out" : "Check in"}
                </Button>
                <span className="muted">The first punch of the day is your check-in, the last is your check-out.</span>
              </div>
            </div>
          </Panel>

          {isApprover ? (
            <Panel title="Waiting for your decision">
              <div className="stack">
                <p className="big">{waiting}</p>
                <p className="muted">{waiting === 1 ? "request from your team needs" : "requests from your team need"} a decision.</p>
                <div><Link to="approvals">Open approvals</Link></div>
              </div>
            </Panel>
          ) : (
            <Panel title="Quick links">
              <div className="stack">
                <Link to="leave">Apply for leave</Link>
                <Link to="payslips">View payslips</Link>
                <Link to="attendance">Fix a missed punch</Link>
              </div>
            </Panel>
          )}
        </div>

        <Panel title={`Leave balance, ${year}`} actions={<Link to="leave">Apply for leave</Link>}>
          {balances.isLoading ? <Loading /> : (
            <div className="stack">
              {(balances.data ?? []).map((b) => (
                <BalanceRuler
                  key={b.id} label={b.leave_type_name}
                  total={Number(b.allocated) + Number(b.carried_forward)} used={Number(b.used)} pending={Number(b.pending)}
                />
              ))}
              {balances.data?.length === 0 && <p className="muted">No leave balances allocated for {year} yet. Ask HR to allocate them.</p>}
            </div>
          )}
        </Panel>
      </NeedsProfile>
    </div>
  );
}
