import { displayTimestamp } from "@platform/ui";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useVacancyHistory, useVacancyList, useVacancyOptions, useVacancyWrite } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import type { Job, VacancyOptions } from "../types";
import { VacancyForm } from "./VacancyForm";
import "./vacancy.css";

type Props = { candidates?: (job: Job) => ReactNode };
const states = ["open", "draft", "closed"] as const;
const date = (value?: string | null) => value ? displayTimestamp(value) : "—";

export function VacancyManagement({ candidates }: Props) {
  const { me, can } = useAccess();
  const manage = can("recruitment.manage");
  const scope = [me?.user.id, me?.active_assignment_id, manage].join("/");
  return <Workspace key={scope} scope={scope} manage={manage} candidates={candidates} />;
}

function Workspace({ scope, manage, candidates }: Props & { scope: string; manage: boolean }) {
  const [params, setParams] = useSearchParams();
  const jobs = useVacancyList(scope, manage);
  const options = useVacancyOptions(scope, manage);
  const write = useVacancyWrite();
  const [search, setSearch] = useState("");
  const [company, setCompany] = useState("");
  const [department, setDepartment] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const [editing, setEditing] = useState<Job | null>();
  const [message, setMessage] = useState("");
  const rows = jobs.error ? [] : jobs.data ?? [];
  const id = params.get("job");
  const selected = rows.find((r) => r.id === id);
  const history = useVacancyHistory(scope, manage && !candidates ? selected?.id : undefined);
  const choices: VacancyOptions = options.data ?? {};
  const label = (field: string, value?: string | null) =>
    choices[field]?.find((v) => v.id === value)?.name ?? (value ? "Unavailable" : "—");
  const query = search.trim().toLowerCase();
  const filtered = rows.filter((row) => (!company || row.company === company)
    && (!department || row.department === department) && (!status || row.status === status)
    && [row.title, row.vacancy_code].some((value) => value?.toLowerCase().includes(query)));
  const last = Math.max(0, Math.ceil(filtered.length / 15) - 1);
  const current = Math.min(page, last);

  function lifecycle(row: Job) {
    const close = row.status === "open";
    const action = close ? "Close" : row.status === "closed" ? "Reopen" : "Open";
    return <button disabled={write.isPending || (!close && !row.remaining)}
      onClick={() => {
        if (!window.confirm(action + " vacancy " + row.title + "?")) return;
        setMessage("");
        write.mutate({ id: row.id, action: close ? "close" : "open" }, {
          onSuccess: (saved) => setMessage(saved.title + " is " + saved.status + "."),
        });
      }}>{action}</button>;
  }

  function actions(row: Job) {
    const controls = <>
      {!selected && <button onClick={() => setParams({ job: row.id })}>
        {candidates ? "View applicants" : "Details"}
      </button>}
      {manage && !candidates && <>
        <button disabled={!options.data || !!options.error || write.isPending} onClick={() => setEditing(row)}>Edit</button>
        {lifecycle(row)}
        <Link to={"/hrms/recruitment?job=" + row.id}>{row.status === "open" ? "View / add applicants" : "View applicants"}</Link>
      </>}
    </>;
    if (selected || !manage || candidates) return <div className="vac-actions">{controls}</div>;
    return <VacancyActions name={row.vacancy_code ?? row.title}>{controls}</VacancyActions>;
  }

  if (editing !== undefined && options.data && !options.error && !jobs.error && manage) {
    return <section className="vacancy">
      <VacancyForm job={editing ?? undefined} options={options.data} done={(saved) => {
        setEditing(undefined);
        if (saved) {
          setMessage((saved.vacancy_code ?? saved.title) + " saved.");
          setParams({ job: saved.id });
        }
      }} />
    </section>;
  }

  return <section className="vacancy">
    <header className="vac-head">
      <h1>{candidates ? "Candidates" : manage ? "Vacancy Management" : "Internal vacancies"}</h1>
      <div className="vac-actions">
        {id && <button onClick={() => { setParams({}); setMessage(""); }}>All vacancies</button>}
        <button disabled={jobs.isFetching} onClick={() => {
          void jobs.refetch();
          if (manage) void options.refetch();
          if (selected && !candidates && manage) void history.refetch();
        }}>Refresh</button>
        {manage && !candidates && <button className="vac-primary" disabled={!options.data || !!options.error || !!jobs.error || write.isPending}
          onClick={() => setEditing(null)}>+ Create vacancy</button>}
      </div>
    </header>
    <ErrorNote error={jobs.error ?? options.error ?? write.error} />
    {message && <p role="status">{message}</p>}
    {jobs.isLoading ? <p role="status">Loading vacancies…</p> : id ? selected ?
      <div className="vac-card">
        <div className="vac-head"><h2>{selected.title}</h2><span className="vac-state">{selected.status}</span></div>
        <p>{selected.vacancy_code ?? "Legacy vacancy"} · {selected.openings} openings</p>
        {candidates ? candidates(selected) : <>
          {actions(selected)}
          <Details job={selected} choices={choices} />
          {manage && <>
            <h3>History</h3>
            <ErrorNote error={history.error} />
            {history.isLoading && <p>Loading history…</p>}
            {history.data?.length === 0 && <p>No events recorded.</p>}
            {history.data?.map((e, i) => <p key={i}>
              {displayTimestamp(e.created_at)} · {e.actor} · {e.action} · {e.fields.join(", ")}
            </p>)}
          </>}
        </>}
      </div> : <p role="status">Vacancy unavailable.</p> : <>
      {manage && <div className="vac-stats">
        {["", ...states].map((value) => <button key={value} aria-pressed={status === value}
          onClick={() => { setStatus(value); setPage(0); }}>
          {value || "Total"} <strong>{value ? rows.filter((r) => r.status === value).length : rows.length}</strong>
        </button>)}
      </div>}
      <div className="vac-filters">
        <input type="search" aria-label="Search vacancies" placeholder="Search number or title"
          value={search} onChange={(e) => { setSearch(e.target.value); setPage(0); }} />
        {manage && <>
          <select aria-label="Company filter" value={company} onChange={(e) => {
            setCompany(e.target.value); setDepartment(""); setPage(0);
          }}>
            <option value="">All companies</option>
            {choices.company?.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
          </select>
          <select aria-label="Department filter" value={department} onChange={(e) => {
            setDepartment(e.target.value); setPage(0);
          }}>
            <option value="">All departments</option>
            {choices.department?.filter((v) => !company || v.company === company)
              .map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
          </select>
          <select aria-label="Status filter" value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }}>
            <option value="">All statuses</option>
            {states.map((v) => <option key={v} value={v}>{v}</option>)}
          </select>
        </>}
      </div>
      <div className="vac-scroll" role="region" aria-label="Vacancies" tabIndex={0}>
        <table>
          <thead><tr>
            <th>Vacancy ID</th><th>Position</th><th>Status</th><th>Openings</th>
            {manage && <><th>Filled</th><th>Remaining</th></>}
            <th style={{ whiteSpace: "nowrap" }}>Closing Date</th>
            <th style={{ width: "1%", textAlign: "center" }}>Actions</th>
          </tr></thead>
          <tbody>{filtered.slice(current * 15, current * 15 + 15).map((row) => <tr key={row.id}>
            <td style={{ whiteSpace: "nowrap" }}>{row.vacancy_code ?? "Legacy"}</td>
            <td><strong>{row.title}</strong>{manage && row.department && <small>{label("department", row.department)}</small>}</td>
            <td><span className="vac-state">{row.status}</span></td>
            <td>{row.openings}</td>
            {manage && <><td>{row.filled}</td><td>{row.remaining}</td></>}
            <td style={{ whiteSpace: "nowrap" }}>{date(row.closes_on)}</td>
            <td style={{ textAlign: "center", whiteSpace: "nowrap" }}>{actions(row)}</td>
          </tr>)}</tbody>
        </table>
      </div>
      {!filtered.length && !jobs.error && <p>No matching vacancies.</p>}
      <footer className="vac-head">
        <span>{filtered.length} vacancies</span>
        <div className="vac-actions">
          <button disabled={!current} onClick={() => setPage(current - 1)}>Previous</button>
          Page {current + 1} of {last + 1}
          <button disabled={current === last} onClick={() => setPage(current + 1)}>Next</button>
        </div>
      </footer>
    </>}
  </section>;
}

function VacancyActions({ name, children }: { name: string; children: ReactNode }) {
  const id = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const items = "button:enabled, a[href]";

  useEffect(() => {
    const box = panel.current!;
    const button = trigger.current!;
    function position() {
      const rect = button.getBoundingClientRect();
      const below = window.innerHeight - rect.bottom - 12;
      const above = rect.top - 12;
      const up = below < box.scrollHeight + 2 && above > below;
      box.style.maxHeight = Math.max(0, up ? above : below) + "px";
      box.style.top = (up ? rect.top - box.offsetHeight - 4 : rect.bottom + 4) + "px";
      box.style.left = Math.max(8, Math.min(rect.right, window.innerWidth - 8) - box.offsetWidth) + "px";
    }
    function closeOnScroll(event: Event) {
      if (!box.contains(event.target as Node)) box.hidePopover();
    }
    function detach() {
      window.removeEventListener("resize", position);
      document.removeEventListener("scroll", closeOnScroll, true);
    }
    function toggle() {
      if (!box.matches(":popover-open")) return detach();
      position();
      box.querySelector<HTMLElement>(items)?.focus({ preventScroll: true });
      window.addEventListener("resize", position);
      document.addEventListener("scroll", closeOnScroll, true);
    }
    box.addEventListener("toggle", toggle);
    return () => {
      detach();
      box.removeEventListener("toggle", toggle);
    };
  }, []);

  return <>
    <button
      type="button"
      ref={trigger}
      aria-label={"Actions for " + name}
      aria-controls={id}
      {...{ popovertarget: id }}
      style={{ padding: "0.25rem 0.75rem", fontSize: "1.25rem" }}
    >
      ⋮
    </button>
    <div
      id={id}
      ref={panel}
      {...{ popover: "auto" }}
      style={{
        position: "fixed", inset: "auto", margin: 0, padding: "0.5rem",
        maxWidth: "calc(100vw - 16px)", boxSizing: "border-box", overflow: "auto",
        background: "#FFFFFF", border: "1px solid #33338F", borderRadius: "0.5rem",
        whiteSpace: "normal", textAlign: "left",
      }}
      onClickCapture={(event) => {
        if ((event.target as Element).closest(items)) event.currentTarget.hidePopover();
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.preventDefault();
          event.currentTarget.hidePopover();
          trigger.current?.focus();
        }
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
          event.preventDefault();
          const options = Array.from(event.currentTarget.querySelectorAll<HTMLElement>(items));
          const index = options.indexOf(event.target as HTMLElement);
          const delta = event.key === "ArrowDown" ? 1 : -1;
          options[(index + delta + options.length) % options.length]?.focus();
        }
      }}
    >
      <div className="vac-actions" style={{ display: "grid", gap: "0.375rem", alignItems: "stretch" }}>
        {children}
      </div>
    </div>
  </>;
}

function Details({ job, choices }: { job: Job; choices: VacancyOptions }) {
  const label = (key: string, id?: string | null) => choices[key]?.find((item) => item.id === id)?.name ?? "—";
  const fields = {
    "Employment type": job.employment_type.replace(/_/g, " "),
    "Closing date": date(job.closes_on),
    ...(job.visibility && {
      Company: label("company", job.company), Branch: label("branch", job.branch),
      Department: label("department", job.department), Designation: label("designation", job.designation),
      Location: label("location", job.location), Grade: label("grade", job.grade),
      Classification: label("employment_type_master", job.employment_type_master),
      "Hiring manager": label("hiring_manager", job.hiring_manager),
      Qualification: label("qualification", job.qualification),
      Skills: job.skill_ids?.map((id) => label("skills", id)).join(", "),
      Visibility: job.visibility, Filled: job.filled, Remaining: job.remaining,
      "Experience (years)": (job.min_experience ?? "—") + " to " + (job.max_experience ?? "—"),
      "Annual CTC": (job.min_annual_ctc ?? "—") + " to " + (job.max_annual_ctc ?? "—"),
      Opened: date(job.opened_at), Closed: date(job.closed_at),
    }),
  };
  return <>
    <dl>{Object.entries(fields).map(([key, value]) =>
      <div key={key}><dt>{key}</dt><dd>{value === "" ? "—" : value ?? "—"}</dd></div>)}</dl>
    {(["description", "responsibilities", "requirements"] as const).map((key) =>
      job[key] && <div key={key}><h3>{key}</h3><p>{job[key]}</p></div>)}
  </>;
}
