import { DateControl, displayDate } from "@platform/ui";
import { useState } from "react";
import { useCTCSetup, useCTCWrite } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import { configurationSchema, type CTCForm } from "../schemas/ctc";
import type { CTCSetup, CTCVersion } from "../types";
import "./ctc.css";

const fields = [
  ["basic_percent", "Basic + DA (%)"], ["hra_percent", "HRA (% of basic)"],
  ["employee_pf_percent", "Employee PF (%)"], ["employer_pf_percent", "Employer PF (%)"],
  ["fixed_pf", "Fixed PF (₹)"], ["esi_limit", "ESI gross limit (₹)"],
  ["employee_esi_percent", "Employee ESI (%)"], ["employer_esi_percent", "Employer ESI (%)"],
  ["gratuity_percent", "Gratuity (%)"],
] as const;

function defaults(company: string): CTCForm {
  return {
    company, name: "", effective_from: "",
    basic_percent: "50", hra_percent: "50", employee_pf_percent: "12", employer_pf_percent: "12",
    fixed_pf: "1800", esi_limit: "21000", employee_esi_percent: "0.75",
    employer_esi_percent: "3.25", gratuity_percent: "4.81",
    allowance_slabs: [
      { gross_from: "0", conveyance: "500", medical: "500" },
      { gross_from: "10000.01", conveyance: "1000", medical: "1000" },
      { gross_from: "15000", conveyance: "1600", medical: "1250" },
    ],
    professional_tax_slabs: [],
  };
}

export function CTCConfiguration() {
  const { me } = useAccess();
  const query = useCTCSetup([me?.user.id, me?.active_assignment_id].join("/"));
  const [chosen, choose] = useState("");
  const companies = query.data?.companies ?? [];
  const company = chosen || (companies.length === 1 ? companies[0]?.id ?? "" : "");
  return <section className="ctc">
    <div className="ctc-bar">
      <h1>CTC Configuration</h1>
      <button disabled={query.isFetching} onClick={() => void query.refetch()}>Refresh</button>
    </div>
    <ErrorNote error={query.error} />
    {query.isLoading && <p role="status">Loading configurations…</p>}
    {query.isSuccess && <>
      <label>Company
        <select value={company} onChange={(e) => choose(e.target.value)}>
          <option value="">Select company</option>
          {companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </label>
      {!companies.length && <p>No active companies available.</p>}
      {companies.some((c) => c.id === company) &&
        <Versions key={company} company={company} setup={query.data} />}
    </>}
  </section>;
}

function Versions({ company, setup }: { company: string; setup: CTCSetup }) {
  const { can } = useAccess();
  const write = useCTCWrite();
  const versions = setup.versions.filter((v) => v.company === company);
  const [draft, setDraft] = useState<CTCForm | null>(null);
  const [issue, setIssue] = useState("");
  const locations = setup.locations.filter((l) => l.company === company);
  function open(version?: CTCVersion) {
    setIssue("");
    write.reset();
    setDraft(version ? { ...version, effective_from: "" } : defaults(company));
  }
  function change(version: CTCVersion) {
    const action = version.status === "draft" ? "activate" : "deactivate";
    if (!window.confirm("Confirm " + action + " for version " + version.version + "?")) return;
    setIssue("");
    write.mutate({ path: "ctc-configurations/" + version.id + "/" + action + "/", json: {} });
  }
  if (draft) {
    const allowances = draft.allowance_slabs;
    const taxes = draft.professional_tax_slabs;
    return <form onSubmit={(e) => {
      e.preventDefault();
      const parsed = configurationSchema.safeParse(draft);
      if (!parsed.success) return setIssue(parsed.error.issues[0]?.message ?? "Review the configuration.");
      setIssue("");
      write.mutate({ path: "ctc-configurations/", json: parsed.data }, { onSuccess: () => setDraft(null) });
    }}>
      <fieldset disabled={write.isPending}>
        <legend>New version</legend>
        <div className="ctc-grid">
          <label>Configuration name<input required maxLength={120} value={draft.name}
            onChange={(e) => setDraft({ ...draft, name: e.target.value })} /></label>
          <label>Effective from<DateControl required type="date" value={draft.effective_from}
            onChange={(e) => setDraft({ ...draft, effective_from: e.target.value })} /></label>
          {fields.map(([key, label]) => <label key={key}>{label}
            <input required inputMode="decimal" value={draft[key]}
              onChange={(e) => setDraft({ ...draft, [key]: e.target.value })} />
          </label>)}
        </div>
        <h3>Monthly allowances</h3>
        <p>Start at ₹0. Each gross threshold applies until the next one.</p>
        {allowances.map((band, i) => <div className="ctc-grid" key={i}>
          {(["gross_from", "conveyance", "medical"] as const).map((key) =>
            <label key={key}>{key === "gross_from" ? "Gross from" : key === "medical" ? "Medical" : "Conveyance"}
              <input required inputMode="decimal" value={band[key]} onChange={(e) => setDraft({
                ...draft, allowance_slabs: allowances.map((b, j) => i === j ? { ...b, [key]: e.target.value } : b),
              })} />
            </label>)}
          <button type="button" disabled={allowances.length === 1} onClick={() =>
            setDraft({ ...draft, allowance_slabs: allowances.filter((_, j) => j !== i) })}>Remove</button>
        </div>)}
        <button type="button" onClick={() => setDraft({ ...draft, allowance_slabs: [
          ...allowances, { gross_from: "", conveyance: "", medical: "" },
        ] })}>Add allowance slab</button>
        <h3>Monthly professional tax</h3>
        <p>Leave empty for manual PT. Otherwise add slabs starting at ₹0 for each vacancy location.</p>
        {taxes.map((band, i) => <div className="ctc-grid" key={i}>
          <label>Location<select required value={band.location} onChange={(e) => setDraft({
            ...draft, professional_tax_slabs: taxes.map((b, j) => i === j ? { ...b, location: e.target.value } : b),
          })}>
            <option value="">Select location</option>
            {locations.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
          </select></label>
          {(["gross_from", "amount"] as const).map((key) =>
            <label key={key}>{key === "amount" ? "Tax amount" : "Gross from"}
              <input required inputMode="decimal" value={band[key]} onChange={(e) => setDraft({
                ...draft, professional_tax_slabs: taxes.map((b, j) => i === j ? { ...b, [key]: e.target.value } : b),
              })} />
            </label>)}
          <button type="button" onClick={() =>
            setDraft({ ...draft, professional_tax_slabs: taxes.filter((_, j) => i !== j) })}>Remove</button>
        </div>)}
        <button type="button" disabled={!locations.length} onClick={() => setDraft({
          ...draft, professional_tax_slabs: [...taxes, { location: "", gross_from: "", amount: "" }],
        })}>Add tax slab</button>
        <ErrorNote error={write.error} />
        {issue && <p role="alert">{issue}</p>}
        <div className="ctc-bar">
          <button type="button" onClick={() => { write.reset(); setDraft(null); }}>Cancel</button>
          <button className="ctc-primary" type="submit">Save draft</button>
        </div>
      </fieldset>
    </form>;
  }
  return <>
    <div className="ctc-bar">
      <h2>Version history</h2>
      {can("ctc.create") && <button className="ctc-primary" disabled={write.isPending}
        onClick={() => open()}>New configuration</button>}
    </div>
    <p>The latest active start date on or before today determines the calculation. Deactivation can restore an earlier version.</p>
    <ErrorNote error={write.error} />
    {write.isSuccess && <p role="status">Configuration saved.</p>}
    {!versions.length && <p>No configurations for this company.</p>}
    {versions.map((v) => <details key={v.id}>
      <summary>V{v.version} · {v.name} · {v.status} · From {displayDate(String(v.effective_from ?? ""))}</summary>
      <dl className="ctc-grid">{fields.map(([key, label]) =>
        <div key={key}><dt>{label}</dt><dd>{v[key]}</dd></div>)}</dl>
      {v.allowance_slabs.map((s) => <p key={s.gross_from}>
        From ₹{s.gross_from} · Conveyance ₹{s.conveyance} · Medical ₹{s.medical}
      </p>)}
      {!v.professional_tax_slabs.length && <p>Manual professional tax</p>}
      {v.professional_tax_slabs.map((s) => <p key={s.location + s.gross_from}>
        {locations.find((l) => l.id === s.location)?.name ?? "Inactive location"} · From ₹{s.gross_from} · PT ₹{s.amount}
      </p>)}
      <div className="ctc-bar">
        {can("ctc.create") && <button disabled={write.isPending} onClick={() => open(v)}>Copy to new version</button>}
        {can("ctc.activate") && v.status !== "inactive" &&
          <button disabled={write.isPending} onClick={() => change(v)}>{v.status === "draft" ? "Activate" : "Deactivate"}</button>}
      </div>
    </details>)}
  </>;
}
