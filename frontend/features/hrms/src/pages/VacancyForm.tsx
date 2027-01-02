import { DateControl, localDay } from "@platform/ui";
import { useState, type FormEvent } from "react";
import { useVacancyWrite } from "../api";
import { ErrorNote } from "../components/common";
import { vacancySchema } from "../schemas/vacancy";
import type { Job, VacancyOptions } from "../types";

type Props = { job?: Job; options: VacancyOptions; done: (saved?: Job) => void };
const numberFields = [
  ["min_experience", "Minimum experience (years)"], ["max_experience", "Maximum experience (years)"],
  ["min_annual_ctc", "Minimum annual CTC"], ["max_annual_ctc", "Maximum annual CTC"],
] as const;
const links = ["branch", "department", "designation", "location", "grade", "qualification", "employment_type_master"] as const;

export function VacancyForm({ job, options, done }: Props) {
  const companies = options.company ?? [];
  const [company, setCompany] = useState(job?.company ?? (companies.length === 1 ? companies[0]?.id ?? "" : ""));
  const [branch, setBranch] = useState(job?.branch ?? "");
  const [manager, setManager] = useState(options.hiring_manager?.find((v) => v.id === job?.hiring_manager)?.name ?? "");
  const [issue, setIssue] = useState("");
  const write = useVacancyWrite();
  const managers = (options.hiring_manager ?? []).filter((v) => v.company === company);

  const unavailable = [...links, "hiring_manager" as const].filter((key) =>
    job?.[key] && !options[key]?.some((v) => v.id === job?.[key]));
  const missingSkills = job?.skill_ids?.some((id) => !options.skills?.some((v) => v.id === id));

  function select(key: keyof Job, label: string, required = false) {
    const choices = (options[key] ?? []).filter((item) =>
      (!item.company || item.company === company) && (!item.branch || item.branch === branch));
    const value = String(job?.[key] ?? "");
    const initial = choices.some((item) => item.id === value) ? value : "";
    return (
      <label key={key + company + (key === "location" ? branch : "")}>{label}{required && " *"}
        <select name={key} required={required} defaultValue={initial}
          onChange={key === "branch" ? (e) => setBranch(e.target.value) : undefined}>
          <option value="">Select {label.toLowerCase()}</option>
          {choices.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
        </select>
      </label>
    );
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (write.isPending) return;
    const data = new FormData(event.currentTarget);
    const selected = managers.find((v) => v.name === manager.trim());
    if (manager.trim() && !selected) return setIssue("Select a hiring manager from the suggestions.");
    const fields: Record<string, unknown> = {};
    data.forEach((v, k) => { fields[k] = v; });
    for (const key of links) fields[key] = data.get(key) || null;
    const result = vacancySchema.safeParse({
      ...fields, company, skills: data.getAll("skills"), hiring_manager: selected?.id ?? null,
      closes_on: data.get("closes_on") || null,
    });
    if (!result.success) return setIssue(result.error.issues[0]?.message ?? "Check the fields.");
    if (result.data.openings < (job?.filled ?? 0)) return setIssue("Openings cannot be less than filled positions.");
    setIssue("");
    write.mutate({ id: job?.id, values: result.data }, { onSuccess: (saved) => done(saved) });
  }

  return (
    <form className="vac-card" onSubmit={submit}>
      <h2>{job ? "Edit vacancy" : "Create vacancy"}</h2>
      <p>{job?.vacancy_code ?? "Vacancy number is generated on save."} · * Required</p>
      <fieldset disabled={write.isPending}>
        <legend>Position</legend>
        <label>Job title *<input name="title" required maxLength={200} defaultValue={job?.title} /></label>
        <label>Company *
          <select value={company} disabled={!!job?.company} required onChange={(e) => {
            setCompany(e.target.value); setBranch(""); setManager("");
          }}>
            <option value="">Select company</option>
            {companies.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
          </select>
        </label>
        {select("branch", "Branch")}
        {select("department", "Department", true)}
        {select("designation", "Designation", true)}
        {select("location", "Work location")}
        {select("grade", "Grade")}
        <label>Employment type *
          <select name="employment_type" defaultValue={job?.employment_type ?? "full_time"} required>
            <option value="full_time">Full time</option><option value="part_time">Part time</option>
            <option value="contract">Contract</option><option value="intern">Intern</option>
          </select>
        </label>
        {select("employment_type_master", "Employment classification")}
        <label>Hiring manager
          <input list="vac-managers" value={manager} placeholder="Search name or employee code"
            onChange={(e) => setManager(e.target.value)} />
          <datalist id="vac-managers">
            {managers.map((v) => <option key={v.id} value={v.name} />)}
          </datalist>
        </label>
        <label>Openings *
          <input name="openings" type="number" required min={Math.max(1, job?.filled ?? 0)}
            max={32767} defaultValue={job?.openings ?? 1} />
        </label>
        <label>Visibility *
          <select name="visibility" defaultValue={job?.visibility ?? "internal"}>
            <option value="internal">Internal</option><option value="external">External</option>
            <option value="both">Both</option>
          </select>
        </label>
        <label>Closing date<DateControl min={localDay()} name="closes_on" type="date" defaultValue={job?.closes_on ?? ""} /></label>
      </fieldset>
      <fieldset disabled={write.isPending}>
        <legend>Experience and compensation</legend>
        {select("qualification", "Qualification")}
        {numberFields.map(([key, label]) => <label key={key}>{label}
          <input type="number" name={key} step="0.01" min="0" max={key.endsWith("ctc") ? "9999999999.99" : "99.99"}
            defaultValue={job?.[key] ?? ""} />
        </label>)}
      </fieldset>
      <fieldset disabled={write.isPending}>
        <legend>Required skills</legend>
        <div className="vac-skills">
          {(options.skills ?? []).map((v) => <label key={v.id}>
            <input type="checkbox" name="skills" value={v.id} defaultChecked={job?.skill_ids?.includes(v.id)} />{v.name}
          </label>)}
          {!options.skills?.length && <span>No active skills available.</span>}
        </div>
      </fieldset>
      <fieldset disabled={write.isPending}>
        <legend>Job details</legend>
        {(["description", "responsibilities", "requirements"] as const).map((key) =>
          <label key={key}>{key === "description" ? "Job description" : key === "requirements" ? "Requirements" : "Responsibilities"}
            <textarea name={key} rows={5} defaultValue={job?.[key]} />
          </label>)}
      </fieldset>
      {(unavailable.length > 0 || missingSkills) && <label>
        <input type="checkbox" required />
        I reviewed unavailable selections ({[...unavailable, ...(missingSkills ? ["skills"] : [])].join(", ")}).
        Saving replaces or clears them.
      </label>}
      {issue && <p role="alert">{issue}</p>}
      <ErrorNote error={write.error} />
      <div className="vac-actions">
        <button type="button" disabled={write.isPending} onClick={() => done()}>Cancel</button>
        <button className="vac-primary" type="submit" disabled={write.isPending}>
          {write.isPending ? "Saving…" : job ? "Save changes" : "Save draft"}
        </button>
      </div>
    </form>
  );
}
