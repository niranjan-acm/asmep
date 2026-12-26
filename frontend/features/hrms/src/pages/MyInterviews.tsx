import type { PanelSlot } from "../types";
import { InterviewSummary, scheduleStatuses } from "./InterviewSchedule";
import { FeedbackDetails, InterviewFeedback } from "./InterviewFeedback";
import { RecruitmentList, useRecruitmentScope } from "./JobApplications";

export function MyInterviews() {
  const scope = useRecruitmentScope();
  return <RecruitmentList<PanelSlot> key={scope} resource="my-interviews" title="My Interviews"
    statuses={scheduleStatuses} render={(slot) => <>
      <InterviewSummary slot={slot} />
      {slot.panel[0]?.feedback ? <FeedbackDetails item={slot.panel[0].feedback} /> :
        slot.status === "scheduled" && (Date.parse(slot.starts_at) <= Date.now()
          ? <InterviewFeedback id={slot.id} /> : <p>Refresh at the interview start time to submit feedback.</p>)}
    </>} />;
}
