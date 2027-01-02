import { DateControl, localDay } from "@platform/ui";
import { useEffect, useState } from "react";
import { ApiError, errorMessage } from "@platform/api-client";
import { useSection } from "../hooks/useOnboardingProfile";
import {
  conditions, confidential, draft, fields, label, optional, options, sections, single, steps, type Section,
} from "../schemas/onboardingProfile";
import type { ProfileForm, ProfileRows } from "../types";

type Props = {
  section: Section;
  token: string;
  navigate: (step: Section | "Dashboard" | "Documents Upload", saved?: boolean) => void;
  exit: (message: string) => void;
  dirty: (value: boolean) => void;
  busy: (value: boolean) => void;
};
const hints: Partial<Record<Section, string>> = {
  family: "Include spouse details if married.",
  experience: "Freshers can select No previous employment.",
  references: "Add at least two non-relative professional references. Enter an email or phone for each.",
  emergency: "The first contact is your primary emergency contact.",
  skills: "Select at least one language and indicate how you use it.",
  kyc: "Complete the identity fields required by HR. Include issue date, expiry date and place for each passport or driving licence.",
  education: "Start with your most recent qualification.",
};
const style = `
.ob-portal .ob-fields {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:14px;}
.ob-portal .ob-fields :is(input,select,textarea) {width:100%;min-width:0;margin:5px 0 0;font:inherit;background:#FFFFFF;color:#383838;border:1px solid #33338F;border-radius:6px;padding:10px;}
.ob-portal fieldset {border:1px solid #D9D9EA;border-radius:8px;min-width:0;padding:16px;margin:16px 0;}
.ob-portal legend {color:#010073;font-weight:bold;}
.ob-portal .ob-actions {display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;}
.ob-portal button.ob-secondary {background:#FFFFFF;color:#010073;}
.ob-portal button:disabled {opacity:.65;}
`;

function controlType(key: string) {
  if (/(date|_issue|_expiry|anniversary)/.test(key)) return "date";
  if (key.endsWith("email")) return "email";
  if (/(_year|percentage|annual_ctc)/.test(key)) return "number";
  return confidential.includes(key) ? "password" : "text";
}

function blankRows(form: ProfileForm): ProfileRows {
  return Object.fromEntries(Object.entries(form.data).map(([group, rows]) => {
    if (rows.length || optional.includes(group) || group === "skills") return [group, rows];
    return [group, group === "references" ? [{}, {}] : [{}]];
  }));
}

export function OnboardingProfile(props: Props) {
  const { section, token, exit, dirty, navigate, busy } = props;
  const { form, save } = useSection(token, section);
  const [editing, setEditing] = useState<ProfileRows | null>(null);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    document.querySelector<HTMLElement>(".ob-portal article")?.scrollIntoView({ block: "start" });
  }, [section]);
  const fault = form.error ?? save.error;
  useEffect(() => {
    if (fault instanceof ApiError && [401, 403].includes(fault.status)) exit("Sign in again or contact HR.");
  }, [exit, fault]);
  useEffect(() => {
    if (!editing) return;
    function warn(e: BeforeUnloadEvent) { e.preventDefault(); e.returnValue = ""; }
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [editing]);
  if (form.error) return <p role="alert">{errorMessage(form.error)} <button onClick={() => void form.refetch()}>Retry</button></p>;
  if (!form.data) return <p>Loading section…</p>;
  const info = form.data;
  const data = editing ?? blankRows(info);
  const index = steps.indexOf(section);
  function update(group: string, rows: Record<string, string>[]) {
    dirty(true);
    setNotice("");
    save.reset();
    setEditing({ ...data, [group]: rows });
  }
  function submit(operation: "draft" | "complete" | "skip") {
    if (save.isPending) return;
    const result = draft.safeParse(data);
    if (!result.success) { setNotice("Limit each entry to 4,000 characters and each group to 50 rows."); return; }
    busy(true);
    save.mutate({ operation, data: result.data, revision: info.revision }, {
      onSuccess: () => {
        dirty(false);
        setEditing(null);
        if (operation === "draft") setNotice("Draft saved.");
        else navigate(steps[index + 1] ?? "Documents Upload", true);
      },
      onSettled: () => busy(false),
    });
  }
  return <form autoComplete="off" onSubmit={e => { e.preventDefault(); submit("complete"); }}>
    <style>{style}</style>
    <h1>{sections[section]}</h1>
    {info.locked && <p>Submitted for review. Only requested corrections are editable.</p>}
    {info.correction && <p role="alert">{info.correction}</p>}
    <fieldset disabled={info.locked}>
    <p>Section {index + 1} of {steps.length} · * Required to continue</p>
    {hints[section] && <p>{hints[section]}</p>}
    {info.previous_address && <p>Address from application for review: {info.previous_address}</p>}
    {Object.entries(data).map(([group, rows]) => <div key={group}>
      <h2>{label(group)}</h2>
      {rows.map((row, i) => <fieldset disabled={save.isPending} key={i}>
        <legend>{group === "addresses" ? label(row.address_type ?? "") + " address" : label(group) + (single.includes(group) ? "" : " " + (i + 1))}</legend>
        {group === "addresses" && i === 1 && <button type="button" className="ob-secondary" onClick={() =>
          update(group, [rows[0]!, { ...rows[0], address_type: "permanent", id: row.id ?? "" }])}>Copy present address</button>}
        <div className="ob-fields">
          {(fields[group] ?? "").split(" ").map(spec => {
            const key = spec.replace("*", "");
            const condition = conditions[key];
            if (key === "address_type" || (condition && row[condition] !== "yes")) return null;
            const choices = info.choices[key] ?? options[key]?.map(value => [value, label(value)]);
            const saved = info.masked.includes(key);
            const required = !saved && (spec.endsWith("*") || !!condition || info.required_identity.includes(key));
            const value = row[key] ?? "";
            function change(next: string) {
              update(group, rows.map((item, n) => n === i ? { ...item, [key]: next } : item));
            }
            return <label key={key}>{label(key)}{required && " *"}
              {choices ? <select required={required} value={value} onChange={e => change(e.target.value)}>
                <option value="">Select</option>
                {choices.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
              </select> : <DateControl type={controlType(key)}
                max={["date_of_birth", "wedding_anniversary", "passport_issue", "licence_issue"].includes(key) ||
                  (group === "experience" && ["from_date", "to_date"].includes(key))
                  ? localDay() : key === "to_year" ? new Date().getFullYear() : undefined} step="any" required={required}
                autoComplete={confidential.includes(key) ? "new-password" : "off"}
                placeholder={saved ? "Saved · enter to replace" : ""}
                value={value} onChange={e => change(e.target.value)} />}
            </label>;
          })}
        </div>
        {!single.includes(group) && <div className="ob-actions"><button type="button" className="ob-secondary"
          onClick={() => update(group, rows.filter((_, n) => n !== i))}>Remove entry</button></div>}
      </fieldset>)}
      {!single.includes(group) && <button type="button" disabled={save.isPending || rows.length >= 50}
        className="ob-secondary" onClick={() => update(group, [...rows, {}])}>Add {label(group)} entry</button>}
    </div>)}
    {notice && <p role="status">{notice}</p>}
    {save.error && <p role="alert">{errorMessage(save.error)}</p>}
    <div className="ob-actions">
      <button type="button" className="ob-secondary" disabled={save.isPending} onClick={() => navigate(steps[index - 1] ?? "Dashboard")}>Previous</button>
      <button type="button" disabled={save.isPending} onClick={() => submit("draft")}>Save Draft</button>
      {optional.includes(section) && !data[section]?.length && <button type="button" disabled={save.isPending}
        onClick={() => submit("skip")}>{section === "experience" ? "No previous employment" : "Not applicable"}</button>}
      <button disabled={save.isPending} type="submit">{save.isPending ? "Saving…" : index === steps.length - 1 ? "Save & Review" : "Save & Next"}</button>
    </div>
    </fieldset>
  </form>;
}
