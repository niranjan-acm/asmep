import { post } from "@platform/api-client";
import { Button, DataTable, Input, Notice, Panel, StatusBadge } from "@platform/ui";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";

import { HR, useAction, useList } from "../api";
import { ErrorNote } from "../components/common";
import type { Applicant, Job } from "../types";
import { CandidateManagement } from "./CandidateManagement";
import { VacancyManagement } from "./VacancyManagement";

const NEXT: Record<string, string> = { applied: "screening", screening: "interview", interview: "offered" };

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
  const [hiring, setHiring] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [joining, setJoining] = useState(new Date().toLocaleDateString("en-CA"));
  const move = useAction((v: { id: string; status: string }) => post(`${HR}/applicants/${v.id}/move/`, { status: v.status }), ["applicants"]);
  const hire = useAction((v: { id: string }) => post(`${HR}/applicants/${v.id}/hire/`, { employee_code: code, date_of_joining: joining, company: companyId }), ["applicants", "jobs", "employees", "vacancy-choices"]);

  return (
    <Panel title={`Candidates for ${job.title}`} flush>
      <div className="panel-body stack">
        <ErrorNote error={move.error ?? hire.error ?? apps.error} />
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
            if (r.status === "hired" || r.status === "rejected") return null;
            if (hiring === r.id) return (
              <span className="row">
                <label className="required-inline"><Input aria-label="Employee code" placeholder="Employee code" value={code} onChange={(e) => setCode(e.target.value)} style={{ width: 130 }} /></label>
                <Input aria-label="Joining date" type="date" value={joining} onChange={(e) => setJoining(e.target.value)} />
                <Button small variant="primary" disabled={!available || !code || !joining || hire.isPending} onClick={() => hire.mutate({ id: r.id }, { onSuccess: () => setHiring(null) })}>Confirm hire</Button>
                <Button small variant="ghost" onClick={() => setHiring(null)}>Back</Button>
              </span>
            );
            return (
              <span className="row">
                {NEXT[r.status] && <Button small onClick={() => move.mutate({ id: r.id, status: NEXT[r.status] })}>Move to {NEXT[r.status]}</Button>}
                {available && r.status === "offered" && <Button small variant="primary" onClick={() => setHiring(r.id)}>Hire</Button>}
                <Button small variant="danger" onClick={() => move.mutate({ id: r.id, status: "rejected" })}>Reject</Button>
              </span>
            );
          } },
        ]}
      />
    </Panel>
  );
}
