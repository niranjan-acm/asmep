import { DateControl, localDay } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { useCandidateDuplicates, useCandidateOptions, useCandidateSave, useVacancyList } from "../api";
import { ErrorNote } from "../components/common";
import { candidateSchema } from "../schemas/candidate";
import type { CandidateDetail, CandidateEducation, CandidateExperience, ResumePreview } from "../types";
import { ResumeReview } from "./ResumeReview";

const groups = {
  "Personal details": ["first_name", "middle_name", "last_name", "birth_date", "gender"],
  Contact: ["email", "phone", "alternate_phone", "address", "city", "state", "pin_code"],
  Professional: ["current_company", "designation", "experience_years", "current_ctc", "expected_ctc", "notice_days", "available_on"],
  Recruitment: ["reference", "remarks"],
};
const numeric = ["current_ctc", "expected_ctc", "experience_years", "notice_days"];
function latestBirthDate() {
  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);
  return localDay(yesterday);
}

const dates = ["birth_date", "available_on"];
const labels: Record<string, string> = {
  first_name: "First name *", current_ctc: "Current annual CTC", expected_ctc: "Expected annual CTC",
  notice_days: "Notice period (days)", available_on: "Expected joining date", birth_date: "Date of birth",
};
const title = (key: string) => labels[key] ?? (key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, " "));
const emptyEducation = { qualification: "", institute: "", passing_year: null };
const emptyWork = { employer: "", position: "", started_on: null, ended_on: null };

type Props = {
  scope: string; job: string; initial?: CandidateDetail;
  choose: (id: string) => void; close: (notice?: string) => void;
};

export function CandidateForm({ scope, job, initial: loaded, choose, close }: Props) {
  const [initial] = useState<CandidateDetail | undefined>(loaded);
  const options = useCandidateOptions(scope);
  const jobs = useVacancyList(scope, true);
  const save = useCandidateSave();
  const matches = useCandidateDuplicates();
  const [fields, setFields] = useState<Record<string, string>>(() => {
    const source: Record<string, unknown> = initial ?? {};
    return Object.fromEntries([...Object.values(groups).flat(), "source"].map((k) => [k, String(source[k] ?? "")]));
  });
  const [vacancy, setVacancy] = useState(job || initial?.draft_job || "");
  const [education, setEducation] = useState<CandidateEducation[]>(initial?.education ?? []);
  const [experience, setExperience] = useState<CandidateExperience[]>(initial?.experience ?? []);
  const [links, setLinks] = useState({ skills: initial?.skills ?? [], languages: initial?.languages ?? [] });
  const [suggested, setSuggested] = useState<string[]>([]);
  const [edited, setEdited] = useState<string[]>([]);
  const [file, setFile] = useState<File>();
  const [busy, setBusy] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [issue, setIssue] = useState("");
  const available = (jobs.data ?? []).filter((j) => j.status === "open" && j.remaining && j.company);
  const applied = initial?.applications.some((a) => a.job_id === vacancy);
  const choices = (key: string) => options.data?.[key] ?? [];
  const mark = (key: string) => {
    setEdited((old) => [...new Set([...old, key])]);
    setSuggested((old) => old.filter((k) => k !== key));
    setReviewed(false);
    if (key === "email" || key === "phone") { matches.reset(); setConfirmed(false); }
  };

  function fill(result: ResumePreview) {
    const updates: Record<string, string> = {};
    const keys: string[] = [];
    for (const [key, value] of Object.entries(result.fields)) {
      if (edited.includes(key)) continue;
      if ((key === "skills" || key === "languages") && Array.isArray(value) && !links[key].length) {
        setLinks((old) => ({ ...old, [key]: value }));
        keys.push(key);
      } else if (Object.prototype.hasOwnProperty.call(fields, key) && !fields[key] && typeof value === "string") {
        updates[key] = value;
        keys.push(key);
      }
    }
    const { qualification, institute, passing_year } = result.fields;
    if (!education.length && !edited.includes("education") && typeof qualification === "string") {
      setEducation([{ qualification, institute: typeof institute === "string" ? institute : "",
        passing_year: passing_year ? Number(passing_year) : null }]);
      keys.push("education");
    }
    setFields((old) => ({ ...old, ...updates }));
    setSuggested((old) => [...new Set([...old, ...keys])]);
    matches.reset();
    setConfirmed(false);
    setReviewed(false);
  }

  function check() {
    setConfirmed(false);
    matches.mutate({ email: fields.email?.trim() ?? "", phone: fields.phone ?? "", exclude: initial?.id });
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (save.isPending || busy || matches.isPending) return;
    const submitNow = (event.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "submit";
    if (!reviewed) return setIssue("Review the details and confirm before saving.");
    if (submitNow && applied) return setIssue("Already applied to this vacancy.");
    const values: Record<string, unknown> = Object.fromEntries(Object.entries(fields).map(([k, v]) => [k, v.trim()]));
    for (const k of numeric) values[k] = fields[k] ? Number(fields[k]) : null;
    for (const k of [...dates, "source"]) values[k] = fields[k] || null;
    const payload = candidateSchema.safeParse({
      ...values, ...links, education, experience, revision: initial?.revision, draft_job: vacancy || null,
      submit: submitNow, reviewed, duplicates_reviewed: confirmed && !!matches.data?.length,
    });
    if (!payload.success) {
      const error = payload.error.issues[0];
      return setIssue([error?.path.join(" "), error?.message].filter(Boolean).join(" · "));
    }
    if (matches.data?.length && !confirmed) return setIssue("Review the potential matches.");
    setIssue("");
    const persist = () => save.mutate({ id: initial?.id, payload: payload.data, resume: file }, {
      onSuccess: () => close(submitNow ? "Application submitted." : "Profile saved."),
    });
    if (!matches.data && (payload.data.email || payload.data.phone)) {
      matches.mutate({ email: payload.data.email, phone: payload.data.phone, exclude: initial?.id }, {
        onSuccess: (rows) => {
          if (rows.length) setIssue("Possible matches found. Review the Contact section before saving.");
          else persist();
        },
      });
    } else persist();
  }

  return <form onSubmit={submit}>
    <div className="cand-bar">
      <h2>{initial ? "Candidate profile" : "Add candidate"}</h2>
      <button type="button" disabled={save.isPending || matches.isPending} onClick={() => close()}>Back to list</button>
    </div>
    {initial?.applications.map((a) => <p key={a.id}>{a.job__title} · {a.status} · {
      a.resume_version_id ? "Resume v" + initial.resumes.find((r) => r.id === a.resume_version_id)?.version : "No resume"
    }</p>)}
    <ErrorNote error={options.error ?? jobs.error} />
    <div className="cand-layout">
      <fieldset disabled={save.isPending || matches.isPending}>
        <ResumeReview candidate={initial} onFile={(f) => { setFile(f); setReviewed(false); }}
          pending={setBusy} onSuggestions={fill} />
      </fieldset>
      <fieldset disabled={busy || save.isPending || !options.data || matches.isPending}>
        <p>Enter manually or upload a resume. Auto-fill uses empty fields only.</p>
        {!!suggested.length && <p className="cand-note">Review suggestions · {suggested.map(title).join(", ")}</p>}
        <label>Vacancy for submission
          <select value={vacancy} onChange={(e) => { setVacancy(e.target.value); setReviewed(false); }}>
            <option value="">No vacancy selected</option>
            {vacancy && !available.some((j) => j.id === vacancy) && <option value={vacancy}>Unavailable vacancy</option>}
            {available.map((j) => <option key={j.id} value={j.id}>{j.vacancy_code} · {j.title}</option>)}
          </select>
        </label>
        {applied && <p>Already applied. Choose another vacancy to submit again.</p>}
        {Object.entries(groups).map(([group, names]) => <section key={group}>
          <h3>{group}</h3><div className="cand-grid">
            {names.map((key) => <label key={key}>{title(key)}
              <DateControl max={key === "birth_date" ? latestBirthDate() : undefined} value={fields[key] ?? ""} required={key === "first_name"}
                type={dates.includes(key) ? "date" : numeric.includes(key) ? "number" : key === "email" ? "email" : "text"}
                step={key === "notice_days" ? 1 : "any"} onChange={(e) => {
                  setFields({ ...fields, [key]: e.target.value }); mark(key);
                }} />
            </label>)}
          </div>
          {group === "Contact" && <>
            <button type="button" onClick={check}>Check duplicates</button>
            <ErrorNote error={matches.error} />
            {matches.data?.length === 0 && <p>No matching profiles found.</p>}
            {!!matches.data?.length && <section className="cand-note">
              <h4>Possible matches</h4>
              {matches.data.map((m) => <p key={m.id}>
                <button type="button" onClick={() => {
                  if (window.confirm("Discard unsaved edits and open this profile?")) choose(m.id);
                }}>{m.first_name} {m.last_name} · {m.email} · {m.phone}</button>
              </p>)}
              <label><input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
                Reviewed matches. Keep profiles separate.</label>
            </section>}
          </>}
        </section>)}
        <label>Recruitment source<select value={fields.source} onChange={(e) => {
          setFields({ ...fields, source: e.target.value }); mark("source");
        }}>
          <option value="">Select source</option>
          {choices("source").map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
        </select></label>
        {(["skills", "languages"] as const).map((key) => <section key={key}>
          <h3>{title(key)}</h3>
          <div className="cand-grid cand-checks">{choices(key).map((item) => <label key={item.id}>
            <input type="checkbox" checked={links[key].includes(item.id)} onChange={(e) => {
              setLinks({ ...links, [key]: e.target.checked ? [...links[key], item.id] : links[key].filter((v) => v !== item.id) });
              mark(key);
            }} /> {item.name}
          </label>)}</div>
          {links[key].filter((id) => !choices(key).some((v) => v.id === id)).map((id) =>
            <button type="button" key={id} onClick={() => {
              setLinks({ ...links, [key]: links[key].filter((v) => v !== id) }); mark(key);
            }}>Remove unavailable selection</button>)}
        </section>)}
        <h3>Education</h3>
        {education.map((row, i) => <div key={i} className="cand-grid">
          <label>Qualification<select required value={row.qualification} onChange={(e) => {
            setEducation(education.map((v, n) => n === i ? { ...v, qualification: e.target.value } : v)); mark("education");
          }}>
            <option value="">Select qualification</option>
            {choices("qualification").map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
          </select></label>
          <label>Institute<input value={row.institute} onChange={(e) => {
            setEducation(education.map((v, n) => n === i ? { ...v, institute: e.target.value } : v)); mark("education");
          }} /></label>
          <label>Passing year<input type="number" max={new Date().getFullYear()} value={row.passing_year ?? ""} onChange={(e) => {
            setEducation(education.map((v, n) => n === i ? { ...v, passing_year: Number(e.target.value) || null } : v));
            mark("education");
          }} /></label>
          <button type="button" onClick={() => { setEducation(education.filter((_, n) => n !== i)); mark("education"); }}>Remove</button>
        </div>)}
        <button type="button" onClick={() => { setEducation([...education, emptyEducation]); mark("education"); }}>+ Qualification</button>
        <h3>Employment history</h3>
        {experience.map((row, i) => <div key={i} className="cand-grid">
          {(["employer", "position", "started_on", "ended_on"] as const).map((key) =>
            <label key={key}>{title(key)}<DateControl max={key.endsWith("_on") ? localDay() : undefined} value={row[key] ?? ""} required={key === "employer"}
              type={key.endsWith("_on") ? "date" : "text"} onChange={(e) => {
                setExperience(experience.map((v, n) => n === i ? { ...v, [key]: e.target.value || (key.endsWith("_on") ? null : "") } : v));
                mark("experience");
              }} /></label>)}
          <button type="button" onClick={() => { setExperience(experience.filter((_, n) => n !== i)); mark("experience"); }}>Remove</button>
        </div>)}
        <button type="button" onClick={() => { setExperience([...experience, emptyWork]); mark("experience"); }}>+ Employer</button>
        <p><label><input type="checkbox" checked={reviewed} onChange={(e) => setReviewed(e.target.checked)} />
          I reviewed the candidate details and resume selection.</label></p>
        {issue && <p role="alert">{issue}</p>}
        <ErrorNote error={save.error} />
        <div className="cand-bar">
          <button type="submit" value="draft">{initial?.submitted ? "Save changes" : "Save draft"}</button>
          <button type="submit" value="submit" className="cand-main" disabled={!vacancy || applied}>Submit application</button>
        </div>
      </fieldset>
    </div>
  </form>;
}
