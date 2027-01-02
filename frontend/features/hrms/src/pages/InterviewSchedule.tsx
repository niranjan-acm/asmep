import { displayTimestamp } from "@platform/ui";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useInterviewAction } from "../api";
import { ErrorNote } from "../components/common";
import type { InterviewSlot, PanelSlot } from "../types";
import { FeedbackDetails } from "./InterviewFeedback";
import { InterviewForm } from "./InterviewForm";
import { RecruitmentList, useRecruitmentScope } from "./JobApplications";

export const scheduleStatuses = ["scheduled", "completed", "cancelled", "rescheduled"];

export function InterviewSummary({ slot }: { slot: PanelSlot }) {
  return <>
    <div className="iv-bar">
      <h2>{slot.candidate} · {slot.title}</h2>
      <span className="iv-status">{slot.status}</span>
    </div>
    <p>Round {slot.number} · {slot.type_name} · Schedule v{slot.revision}</p>
    <p><strong>{displayTimestamp(slot.starts_at)} to {displayTimestamp(slot.ends_at)}</strong></p>
    <p>{slot.mode} · {slot.venue} · Coordinator {slot.contact}</p>
    {slot.instructions && <p>{slot.instructions}</p>}
  </>;
}

function Scheduled({ slot }: { slot: InterviewSlot }) {
  const scope = useRecruitmentScope();
  const [editing, setEditing] = useState(false);
  const action = useInterviewAction();
  const current = slot.status === "scheduled";
  const path = "interviews/" + slot.id + "/";
  function cancel() {
    const reason = window.prompt("Reason for cancellation")?.trim();
    if (reason) action.mutate({ path: path + "cancel/", json: { reason } });
  }
  return <>
    <InterviewSummary slot={slot} />
    <div className="iv-bar">
      <Link to="/hrms/job-applications">Job applications</Link>
      {current && <>
        <button disabled={action.isPending || slot.panel.some((p) => p.feedback)}
          onClick={() => setEditing(true)}>Reschedule</button>
        <button disabled={action.isPending} onClick={cancel}>Cancel interview</button>
      </>}
    </div>
    {current && editing && <InterviewForm application={slot.application} scope={scope} previous={slot}
      company={slot.company} close={() => setEditing(false)} />}
    <details><summary>Panel and feedback ({slot.panel.filter((m) => m.feedback).length}/{slot.panel.length})</summary>
      {slot.panel.map((member) => <div key={member.id}>
        <h3>{member.name}</h3>
        {member.feedback ? <FeedbackDetails item={member.feedback} /> : <p>No feedback submitted</p>}
      </div>)}
    </details>
    <details><summary>Invitation history · {slot.invitations[0]?.status}</summary>
      {slot.invitations.map((inv, index) => <section key={inv.attempt} className="iv-box">
        <strong>Attempt {inv.attempt} · {inv.status}</strong><p>{inv.message}</p>
        {current && index === 0 && <div className="iv-bar">
          <small>Manual delivery only. These actions record delivery status.</small>
          {(inv.status === "pending" ? ["sent", "failed"] : inv.status === "failed" ? ["retry"] : []).map((status) =>
            <button key={status} disabled={action.isPending} onClick={() =>
              action.mutate({ path: path + "delivery/", json: { status, attempt: inv.attempt } })
            }>{status === "retry" ? "Prepare retry" : "Mark " + status}</button>)}
        </div>}
      </section>)}
    </details>
    <ErrorNote error={action.error} />
  </>;
}

export function InterviewSchedule() {
  const scope = useRecruitmentScope();
  return <RecruitmentList<InterviewSlot> key={scope} resource="interviews" title="Interview Schedule"
    statuses={scheduleStatuses} render={(slot) => <Scheduled slot={slot} />} />;
}
