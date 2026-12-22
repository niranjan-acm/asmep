import { post } from "@platform/api-client";
import { Button, DataTable, Field, Input, Notice, PageHeader, Panel, Select, StatusBadge, Textarea } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, RequireHr } from "../components/common";
import type { Applicant, Company, Job } from "../types";

const NEXT: Record<string, string> = { applied: "screening", screening: "interview", interview: "offered" };

export function Recruitment() {
  const jobs = useList<Job>("jobs");
  const companies = useList<Company>("companies");
  const [jobId, setJobId] = useState<string>("");
  const [title, setTitle] = useState("");
  const [openings, setOpenings] = useState("1");
  const [desc, setDesc] = useState("");
  const createJob = useAction((v: object) => post(`${HR}/jobs/`, v), ["jobs"]);
  const jobAction = useAction((v: { id: string; act: "open" | "close" }) => post(`${HR}/jobs/${v.id}/${v.act}/`), ["jobs"]);
  const selected = jobs.data?.find((j) => j.id === jobId);

  return (
    <RequireHr right="recruitment.manage">
      <div className="stack">
        <PageHeader title="Recruitment" subtitle="Post jobs, move candidates through the pipeline, and hire them into the company." />
        <Panel title="Jobs" flush>
          <ErrorNote error={jobAction.error} />
          <DataTable
            rows={jobs.data ?? []} rowKey={(r) => r.id} onRowClick={(r) => setJobId(r.id)}
            empty={<p className="empty">No jobs yet. Create the first one below.</p>}
            columns={[
              { header: "Title", render: (r) => <b>{r.title}</b> },
              { header: "Openings", numeric: true, render: (r) => r.openings },
              { header: "Status", render: (r) => <StatusBadge status={r.status} /> },
              { header: "", render: (r) => (
                <span className="row" onClick={(e) => e.stopPropagation()}>
                  {r.status !== "open" && <Button small onClick={() => jobAction.mutate({ id: r.id, act: "open" })}>Open</Button>}
                  {r.status === "open" && <Button small onClick={() => jobAction.mutate({ id: r.id, act: "close" })}>Close</Button>}
                </span>) },
            ]}
          />
        </Panel>
        <Panel title="New job">
          <form className="stack" onSubmit={(e: FormEvent) => { e.preventDefault(); createJob.mutate({ title, openings: Number(openings), description: desc }, { onSuccess: () => { setTitle(""); setDesc(""); } }); }}>
            <ErrorNote error={createJob.error} />
            <div className="grid-form">
              <Field label="Job title"><Input value={title} onChange={(e) => setTitle(e.target.value)} required /></Field>
              <Field label="Openings"><Input type="number" min="1" value={openings} onChange={(e) => setOpenings(e.target.value)} required /></Field>
            </div>
            <Field label="Description"><Textarea value={desc} onChange={(e) => setDesc(e.target.value)} /></Field>
            <div><Button variant="primary" type="submit" disabled={createJob.isPending}>Create job</Button></div>
          </form>
        </Panel>
        {selected ? <Candidates job={selected} companyId={companies.data?.[0]?.id ?? ""} /> : <Notice tone="info">Select a job above to see its candidates.</Notice>}
      </div>
    </RequireHr>
  );
}

function Candidates({ job, companyId }: { job: Job; companyId: string }) {
  const apps = useList<Applicant>("applicants", { job: job.id });
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [hiring, setHiring] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [joining, setJoining] = useState(new Date().toLocaleDateString("en-CA"));
  const add = useAction((v: object) => post(`${HR}/applicants/`, v), ["applicants"]);
  const move = useAction((v: { id: string; status: string }) => post(`${HR}/applicants/${v.id}/move/`, { status: v.status }), ["applicants"]);
  const hire = useAction((v: { id: string }) => post(`${HR}/applicants/${v.id}/hire/`, { employee_code: code, date_of_joining: joining, company: companyId }), ["applicants", "jobs", "employees"]);

  return (
    <Panel title={`Candidates for ${job.title}`} flush>
      <div className="panel-body stack">
        <ErrorNote error={move.error ?? hire.error ?? add.error} />
        {job.status !== "open" && <Notice tone="warn">This job is {job.status}. Open it to add candidates.</Notice>}
        <form className="row" onSubmit={(e) => { e.preventDefault(); add.mutate({ job: job.id, full_name: name, email }, { onSuccess: () => { setName(""); setEmail(""); } }); }}>
          <label className="required-inline"><Input aria-label="Candidate name" placeholder="Candidate name" value={name} onChange={(e) => setName(e.target.value)} required /></label>
          <label className="required-inline"><Input aria-label="Candidate email" type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <Button type="submit" disabled={add.isPending}>Add candidate</Button>
        </form>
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
                <Button small variant="primary" disabled={!code || !joining || hire.isPending} onClick={() => hire.mutate({ id: r.id }, { onSuccess: () => setHiring(null) })}>Confirm hire</Button>
                <Button small variant="ghost" onClick={() => setHiring(null)}>Back</Button>
              </span>
            );
            return (
              <span className="row">
                {NEXT[r.status] && <Button small onClick={() => move.mutate({ id: r.id, status: NEXT[r.status] })}>Move to {NEXT[r.status]}</Button>}
                {r.status === "offered" && <Button small variant="primary" onClick={() => setHiring(r.id)}>Hire</Button>}
                <Button small variant="danger" onClick={() => move.mutate({ id: r.id, status: "rejected" })}>Reject</Button>
              </span>
            );
          } },
        ]}
      />
    </Panel>
  );
}
