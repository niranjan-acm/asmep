import { displayTimestamp } from "@platform/ui";
import { useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useCTCWorkspace, useInterviewAction, useRecruitmentPage } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import { decisionSchema } from "../schemas/interview";
import type { JobApplication } from "../types";
import { ApplicationTimeline } from "./ApplicationTimeline";
import { InterviewForm } from "./InterviewForm";
import { CTCCalculator } from "./CTCCalculator";
import "./interview.css";

export function useRecruitmentScope() {
  const { me } = useAccess();
  return [me?.user.id, me?.active_assignment_id].join("/");
}

type ListProps<T> = {
  resource: string; title: string; statuses: string[]; job?: string;
  render: (row: T) => ReactNode;
};

export function RecruitmentList<T extends { id: string }>({ resource, title, statuses, job, render }: ListProps<T>) {
  const scope = useRecruitmentScope();
  const [search, setSearch] = useState("");
  const [term, setTerm] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const query = useRecruitmentPage<T>(scope, resource, { job, page, search, status });
  const total = query.data?.count ?? 0;
  return <section className="interviews">
    <header className="iv-bar">
      <h1>{title}</h1>
      <button disabled={query.isFetching} onClick={() => void query.refetch()}>Refresh</button>
    </header>
    <form className="iv-bar iv-filter" onSubmit={(event) => {
      event.preventDefault(); setPage(1); setSearch(term.trim());
    }}>
      <input type="search" aria-label="Search candidates or vacancies" value={term} placeholder="Candidate or vacancy"
        onChange={(e) => setTerm(e.target.value)} />
      {!!statuses.length && <select aria-label="Status" value={status}
        onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
        <option value="">All statuses</option>
        {statuses.map((s) => <option key={s} value={s}>{s}</option>)}
      </select>}
      <button type="submit" className="iv-primary">Search</button>
      {job && <Link to="/hrms/job-applications">All vacancies</Link>}
    </form>
    <ErrorNote error={query.error} />
    {query.isLoading && <p role="status">Loading…</p>}
    {!query.error && query.data && <>
      {!query.data.results.length && <p>No matching records.</p>}
      {query.data.results.map((row) => <article key={row.id}>{render(row)}</article>)}
      <div className="iv-bar">
        <span>{total} records · Page {page}</span>
        <button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
        <button disabled={page * 15 >= total} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </>}
  </section>;
}

const next: Record<string, string[]> = {
  applied: ["screening", "selected"], screening: ["shortlisted", "selected"],
  shortlisted: ["selected"], interview: ["selected"], selected: [], offered: [],
};

function OfferLink({ id, scope }: { id: string; scope: string }) {
  const workspace = useCTCWorkspace(scope, id);
  return workspace.data?.history[0]?.finalized_at
    ? <Link to={"/hrms/offers?application=" + id}>Generate Offer Letter</Link> : null;
}

function Application({ row }: { row: JobApplication }) {
  const scope = useRecruitmentScope();
  const { can } = useAccess();
  const change = useInterviewAction();
  const [view, setView] = useState("");
  const [issue, setIssue] = useState("");
  const [reason, setReason] = useState("");
  const active = row.status !== "offered" && (!!next[row.status] || row.status === "hold");
  const stages = row.status === "hold" ? [row.held_from] : [...(next[row.status] ?? []), "hold"];
  function decide(status: string) {
    const parsed = decisionSchema.safeParse({ status, reason });
    if (!parsed.success) return setIssue(parsed.error.issues[0]?.message ?? "Check the reason.");
    if (!window.confirm("Move " + row.full_name + " to " + status + "?")) return;
    setIssue("");
    change.mutate({ path: "job-applications/" + row.id + "/move/", json: parsed.data },
      { onSuccess: () => { setReason(""); setView(""); } });
  }
  return <>
    <div className="iv-bar">
      <h2>{row.full_name}</h2><span className="iv-status">{row.status}</span>
      <button onClick={() => setView(view === "timeline" ? "" : "timeline")}>Timeline</button>
      {active && <button onClick={() => setView(view === "decision" ? "" : "decision")}>Change stage</button>}
      {row.status === "selected" && can("ctc.calculate") &&
        <button className="iv-primary" aria-expanded={view === "ctc"}
          onClick={() => setView(view === "ctc" ? "" : "ctc")}>Calculate CTC</button>}
      {row.status === "selected" && can("offer.add") && <OfferLink id={row.id} scope={scope} />}
      {row.status === "offered" && can("offer.view") &&
        <Link to={"/hrms/offers?application=" + row.id}>View offers</Link>}
      {["shortlisted", "interview"].includes(row.status) &&
        <button className="iv-primary" onClick={() => setView("schedule")}>Schedule round</button>}
    </div>
    {view === "saved" && <p role="status">Interview scheduled. <Link to="/hrms/interviews">Review invitation</Link></p>}
    <p>{row.title} · {row.email} · {displayTimestamp(row.created_at)}</p>
    {row.status === "onboarding" && can("onboarding.view") &&
      <Link to={"/hrms/pre-onboarding?application=" + row.id}>View onboarding</Link>}
    {view === "ctc" && row.status === "selected" && can("ctc.calculate") &&
      <CTCCalculator key={scope + row.id} scope={scope} application={row.id} />}
    {view === "timeline" && <ApplicationTimeline scope={scope} id={row.id} />}
    {view === "schedule" && row.company && <InterviewForm scope={scope} company={row.company}
      application={row.id} close={(saved) => setView(saved ? "saved" : "")} />}
    {view === "schedule" && !row.company && <p>Set the vacancy company before scheduling.</p>}
    {view === "decision" && active && <>
      <label>Reason (required for hold, rejection, withdrawal or interview waiver)
        <textarea maxLength={1000} value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
      <div className="iv-bar">
        {[...stages, "rejected", "withdrawn"].map((s) => <button key={s} disabled={change.isPending}
          onClick={() => decide(s)}>{s === row.held_from ? "Resume " : "Move to "}{s}</button>)}
      </div>
      {issue && <p role="alert">{issue}</p>}
      <ErrorNote error={change.error} />
    </>}
  </>;
}

export function JobApplications({ selected = false, calculation = false }: { selected?: boolean; calculation?: boolean }) {
  const [params] = useSearchParams();
  const scope = useRecruitmentScope();
  const job = params.get("job") || undefined;
  return <RecruitmentList<JobApplication> key={[scope, job, selected].join("/")}
    resource={selected ? "selected-candidates" : "job-applications"} job={job}
    title={calculation ? "CTC Calculation" : selected ? "Selected Candidates" : "Job Applications"}
    statuses={selected ? [] : [...Object.keys(next), "hold", "withdrawn", "rejected", "onboarding", "hired"]}
    render={(row) => <Application row={row} />} />;
}
