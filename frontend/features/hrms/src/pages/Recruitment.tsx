import { Button, DataTable, Notice, Panel, StatusBadge } from "@platform/ui";
import { Link, useSearchParams } from "react-router-dom";

import { useList } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import type { Applicant, Job } from "../types";
import { CandidateManagement } from "./CandidateManagement";
import { VacancyManagement } from "./VacancyManagement";

export function Recruitment() {
  const [params, setParams] = useSearchParams();
  if (!params.has("job") && !params.has("pipeline")) return <CandidateManagement />;
  return <>
    <Button onClick={() => setParams({})}>Candidate directory</Button>
    <VacancyManagement candidates={(job) => <Candidates key={job.id} job={job} />} />
  </>;
}

function Candidates({ job }: { job: Job }) {
  const companyId = job.company;
  const available = !!companyId && job.status === "open" && (job.remaining ?? 0) > 0;
  const apps = useList<Applicant>("applicants", { job: job.id });
  const { can } = useAccess();

  return (
    <Panel title={`Candidates for ${job.title}`} flush>
      <div className="panel-body stack">
        <ErrorNote error={apps.error} />
        {!companyId && <Notice tone="warn">Edit the vacancy and select a company before hiring.</Notice>}
        {job.status !== "open" && <Notice tone="warn">This job is {job.status}. Open it to add candidates.</Notice>}
        {available && <CandidateManagement job={job.id} />}
      </div>
      <DataTable
        rows={apps.data ?? []} rowKey={(r) => r.id}
        empty={<p className="empty">No candidates yet.</p>}
        columns={[
          { header: "Name", render: (r) => <b>{r.full_name}</b> },
          { header: "Email", render: (r) => r.email },
          { header: "Stage", render: (r) => <StatusBadge status={r.status} /> },
          { header: "", render: (r) => {
            return (
              <span className="row">
                <Link to={"/hrms/job-applications?job=" + job.id}>Track applications</Link>
                {r.status === "offered" && can("offer.view") &&
                  <Link to={"/hrms/offers?application=" + r.id}>Review offer</Link>}
                {r.status === "onboarding" && can("onboarding.view") &&
                  <Link to={"/hrms/pre-onboarding?application=" + r.id}>View onboarding</Link>}
              </span>
            );
          } },
        ]}
      />
    </Panel>
  );
}
