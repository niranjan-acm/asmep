import { useState } from "react";
import { Link } from "react-router-dom";
import type { Me } from "@platform/auth";
import type { PortalModule } from "../config/modules.config";
import { destination } from "../config/routes";
import { actionError, useDashboardAction, useHrmsData } from "../hooks/useDashboard";
import { Metric, Panel } from "./DashboardCards";

export function HrmsDashboard({me,module}: {me: Me; module: PortalModule}) {
  const paths = new Set(module.menus.flatMap(([parent,,children]) =>
    children.map(child => destination(module,child,parent))));
  const has = (key: string) => paths.has("/hrms/" + key);
  const manage = me.permissions.manage_hr && has("attendance-management");
  const personal = !!me.employee && (has("attendance") || has("mobile-punch"));
  const approvals = has("leave-approvals");
  const corrections = has("regularization-approval");
  const {companies,company,choose,today,anchor,day,records,loading,leave,now,zone,
    fixes,confirmPunch,events,cutoffs,calendarError} =
    useHrmsData(me,manage,personal,approvals,corrections,has("leave-calendar") || has("holiday-calendar"),
      has("birthdays-work-anniversaries"),has("payroll-dashboard"));
  const action = useDashboardAction();
  const [checking,setChecking] = useState(false);
  const [notice,setNotice] = useState("");
  const busy = checking || action.isPending;
  async function punch() {
    if (busy) return;
    setChecking(true);
    setNotice("");
    action.reset();
    try {
      if (await confirmPunch()) action.mutate({kind:"punch"});
    } catch {
      setNotice("Could not verify today's attendance. Open My Attendance before retrying.");
    } finally {
      setChecking(false);
    }
  }
  const hour = Number(new Intl.DateTimeFormat("en-GB",{hour:"2-digit",hourCycle:"h23",timeZone:zone}).format(now));
  const name = me.employee?.full_name?.trim().split(/\s+/)[0] || me.user.username;
  const requests = leave.data?.requests ?? [];
  const people = new Map(leave.data?.people?.map(p => [p.id,p.name]));
  const pending = approvals ? requests.filter(r => r.status === "pending" && !r.returned &&
    r.employee !== leave.data?.me).map(r => ({
      kind:"leave-requests" as const,id:r.id,name:r.name,
      detail:r.type+" · "+r.start+" to "+r.end+" · "+r.days+" day(s) · "+r.stage,
    })) : [];
  const adjustments = (fixes.data ?? []).filter(r => corrections && r.status === "pending" &&
    r.employee !== leave.data?.me && people.has(r.employee)).map(r => ({
      kind:"attendance-regularizations" as const,id:r.id,name:people.get(r.employee)!,
      detail:"Attendance correction · "+r.date+" · "+r.requested_check_in+" to "+r.requested_check_out,
    }));
  const queue = [...pending,...adjustments];
  const queueReady = !!leave.data && (approvals || corrections) && (!corrections || !!fixes.data);
  const queueStatus = leave.isLoading || fixes.isLoading ? "Loading…" : "Queue unavailable";
  function decide(item: (typeof queue)[number], decision:"approve"|"reject") {
    if (busy) return;
    const label = decision === "approve" ? "Approve" : "Reject";
    const note = window.prompt(label+" request for "+item.name+"?\n"+item.detail+"\nEnter a decision note:");
    if (note == null) return;
    action.reset();
    if (!note.trim()) {
      setNotice("Enter a decision note to continue.");
      return;
    }
    setNotice("");
    action.mutate({kind:item.kind,id:item.id,decision,note:note.trim()});
  }
  const approved = new Map(requests.filter(r => r.status === "approved" &&
    (approvals || has("leave-calendar") || r.employee === leave.data?.me)).map(r => [r.id,r]));
  function stats(date: string) {
    const daily = records?.filter(r => r.day === date && !["holiday","weekly_off"].includes(r.status));
    if (!daily?.length) return;
    const present = daily.filter(r => r.status === "present" ||
      (date === today && r.status === "incomplete" && r.in && !r.out)).length;
    return {present,total:daily.length,percent:Math.round(100*present/daily.length),
      late:daily.filter(r => r.late).length, leave:daily.filter(r => ["leave","on_leave"].includes(r.status)).length};
  }
  const current = stats(today);
  const format = (date: string, options: Intl.DateTimeFormatOptions) =>
    new Date(date + "T12:00:00Z").toLocaleDateString("en-GB",{...options,timeZone:"UTC"});
  const scope = company?.name || (personal && !manage ? "My attendance" : "Attendance");
  const missing = loading ? "Loading…" : records ? "No scheduled records" : "Unavailable";
  const week = Array.from({length:7},(_,i) => day(i - (anchor.getUTCDay()+6)%7));
  return <div className="db-home">
    <div className="db-line">
      <div><h1>Good {hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening"}, {name}</h1>
        {format(today,{weekday:"long",day:"numeric",month:"long",year:"numeric"})} · {scope}
      </div>
      <div className="db-actions">
        {companies.length > 1 && <select disabled={busy} aria-label="Dashboard company" value={company?.id}
          onChange={e => { action.reset(); setNotice(""); choose(e.target.value); }}>{companies.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select>}
        {has("leave-application") && <Link to="/hrms/leave-application">Apply leave</Link>}
        {personal && <button className="db-punch" disabled={busy} onClick={punch}>
          {checking ? "Checking…" : "Check in / out"}</button>}
      </div>
    </div>
    {(notice || action.error || action.data || action.isPending) && <div role="status" className="db-message">
      {notice || (action.error ? actionError(action.error) : action.isPending ? "Saving…" : action.data)}
    </div>}
    <div className="db-grid">
      <Metric title="Present today" value={current && <>{current.present} <small>/ {current.total}</small></>}
        progress={current?.percent} detail={current ? current.percent + "% attendance" : missing}/>
      <Metric title="On leave" value={current?.leave} detail={current ? "Attendance register" : missing}/>
      <Metric title="Waiting for approval" value={queueReady ? queue.length : undefined}
        detail={queueReady ? [approvals && pending.length+" leave", corrections && adjustments.length+" corrections"].filter(Boolean).join(" · ") : queueStatus}/>
      <Metric title="Late arrivals" value={current?.late} detail={current ? "Flagged today" : missing}/>
    </div>
    <div className="db-pair">
      <Panel title="Attendance this week" action={<span>{scope}</span>}>
        <div className="db-chart">{week.map(date => {
          const pct = date <= today ? stats(date)?.percent : undefined;
          return <div key={date} className={date === today ? "db-today" : ""}>
            <strong>{pct == null ? "—" : pct + "%"}</strong>
            <div style={{height: (pct ?? 0)*1.55}}/>
            {format(date,{weekday:"short"})}
          </div>;
        })}</div>
      </Panel>
      <Panel title="Pending requests" action={approvals && <Link to="/hrms/leave-approvals">All leave requests</Link>}>
        {[...pending.slice(0,adjustments.length ? 2 : 3),...adjustments.slice(0,Math.max(1,3-pending.length))].map(r => <div className="db-item" key={r.kind+r.id}>
          <div><strong>{r.name}</strong><br/>{r.detail}</div>
          <div className="db-decisions">
            <button disabled={busy} onClick={() => decide(r,"approve")}>Approve</button>
            <button disabled={busy} onClick={() => decide(r,"reject")}>Reject</button>
          </div>
        </div>)}
        {!queue.length && <p>{queueReady ? "No pending requests" : queueStatus}</p>}
        {has("regularization-approval") && <Link to="/hrms/regularization-approval">Review attendance corrections</Link>}
      </Panel>
    </div>
    <Panel title="Next 7 days" action={has("leave-calendar") && <Link to="/hrms/leave-calendar">Leave calendar</Link>}>
      <div className="db-week">{Array.from({length:7},(_,i) => {
        const date = day(i);
        const days = leave.data?.days?.filter(d => d.date === date && approved.has(d.request_id)) ?? [];
        const holidays = leave.data?.holidays?.filter(h => h.date === date && (!company || h.company_id === company.id)) ?? [];
        return <div key={date} className={i === 0 ? "db-today" : ""}>
          <strong>{format(date,{weekday:"short",day:"numeric"})}</strong>
          {!i && <b>Today</b>}
          {!holidays.length && records?.some(r => r.day === date && r.status === "holiday") && <b>Holiday</b>}
          {holidays.map(h => <b key={h.company_id+h.name}>{h.name}{h.is_optional && " (optional)"}</b>)}
          {days.map(e => <b key={e.request_id}>{approved.get(e.request_id)?.name} on leave</b>)}
          {events.filter(e => e.date === date).map(e => <b key={e.id}>{e.title} · {e.kind}</b>)}
          {cutoffs.includes(date) && <b>Payroll cutoff</b>}
        </div>;
      })}</div>
      {calendarError && <p role="status">Some calendar data is unavailable.</p>}
      {has("interviews") && <Link to="/hrms/interviews">Interview schedule</Link>}
      {!has("interviews") && has("my-interviews") && <Link to="/hrms/my-interviews">My interviews</Link>}
    </Panel>
  </div>;
}
