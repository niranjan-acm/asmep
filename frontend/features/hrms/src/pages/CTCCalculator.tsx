import { displayTimestamp } from "@platform/ui";
import { useState } from "react";
import { useCTCPreview, useCTCWorkspace, useCTCWrite } from "../api";
import { ErrorNote, useAccess } from "../components/common";
import { calculationSchema, type CTCInputs } from "../schemas/ctc";
import type { CTCSnapshot, CTCWorkspace } from "../types";
import "./ctc.css";

const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
const money = (value?: string | null) => value == null ? "—" : rupees.format(Number(value));
const components = [
  ["basic_da", "Basic + DA"], ["hra", "HRA"], ["conveyance", "Conveyance"], ["medical", "Medical"],
  ["flexi", "Flexi allowance"], ["gross", "Gross salary"], ["employee_pf", "Employee PF"],
  ["employee_esi", "Employee ESI"], ["professional_tax", "Professional tax"], ["estimated_tds", "Estimated TDS"],
  ["deductions", "Total deductions"], ["net_salary", "Estimated in-hand"], ["employer_pf", "Employer PF"],
  ["employer_esi", "Employer ESI"], ["employer_contribution", "Total employer contribution"],
  ["gratuity", "Gratuity"], ["reimbursement", "Reimbursement"], ["variable_pay", "Variable pay"],
  ["rounding_adjustment", "Rounding adjustment"], ["total_ctc", "Total CTC"],
] as const;
const modes = {
  monthly_gross: "Monthly gross",
  annual_ctc: "Annual CTC with percentage PF",
  annual_ctc_fixed_pf: "Annual CTC with fixed PF",
};

function Breakdown({ result }: { result: CTCSnapshot }) {
  return <>
    <p>V{result.version} · {modes[result.inputs.mode]} · Input {money(result.inputs.amount)} · PT {result.tax_source}</p>
    <p>Current {money(result.current)} · Expected {money(result.expected)} · Hike {result.hike_percent == null ? "—" : result.hike_percent + "%"}</p>
    <div className="ctc-scroll">
      <table>
        <caption>Salary estimate in INR</caption>
        <thead><tr><th>Component</th><th>Monthly average</th><th>Annual</th></tr></thead>
        <tbody>{components.map(([key, label]) => <tr key={key}
          className={["gross", "net_salary", "total_ctc"].includes(key) ? "ctc-total" : undefined}>
          <th scope="row">{label}</th><td>{money(result.monthly[key])}</td><td>{money(result.annual[key])}</td>
        </tr>)}</tbody>
      </table>
    </div>
  </>;
}

export function CTCCalculator({ scope, application }: { scope: string; application: string }) {
  const query = useCTCWorkspace(scope, application);
  return <section className="ctc">
    <div className="ctc-bar">
      <h3>CTC calculation</h3>
      <button type="button" disabled={query.isFetching} onClick={() => void query.refetch()}>Refresh</button>
    </div>
    <ErrorNote error={query.error} />
    {query.isLoading && <p role="status">Loading proposals…</p>}
    {query.isSuccess && <Calculator key={JSON.stringify([query.data.version, query.data.history[0]?.id,
      query.data.history[0]?.finalized_at, query.data.current, query.data.expected])}
      application={application} data={query.data} />}
  </section>;
}

function Calculator({ application, data }: { application: string; data: CTCWorkspace }) {
  const { can } = useAccess();
  const latest = data.history[0];
  const preview = useCTCPreview();
  const write = useCTCWrite();
  const [issue, setIssue] = useState("");
  const [inputs, setInputs] = useState<CTCInputs>(() => {
    const previous = latest?.snapshot.inputs;
    return {
      mode: previous?.mode ?? "annual_ctc",
      amount: previous?.amount ?? data.expected ?? "",
      monthly_reimbursement: previous?.monthly_reimbursement ?? "0",
      annual_estimated_tds: previous?.annual_estimated_tds ?? "0",
      annual_variable_pay: previous?.annual_variable_pay ?? "0",
      monthly_professional_tax: data.automatic_pt ? "0" : previous?.monthly_professional_tax ?? "0",
    };
  });
  function update(patch: Partial<CTCInputs>) {
    setInputs({ ...inputs, ...patch });
    setIssue("");
    preview.reset();
    write.reset();
  }
  const busy = preview.isPending || write.isPending;
  const fields = [
    ["amount", inputs.mode === "monthly_gross" ? "Monthly gross" : "Annual CTC"],
    ["monthly_reimbursement", "Monthly reimbursement"], ["annual_variable_pay", "Annual variable pay"],
    ["annual_estimated_tds", "Estimated annual TDS"], ["monthly_professional_tax", "Monthly professional tax"],
  ] as const;
  return <>
    <p>Current annual CTC {money(data.current)} · Expected {money(data.expected)}</p>
    {latest?.finalized_at ? <p role="status">Final annual CTC {money(latest.snapshot.annual.total_ctc)}</p>
      : !data.version ? <p>Activate a configuration for this company before calculating.</p> :
      <form onSubmit={(e) => {
        e.preventDefault();
        const parsed = calculationSchema.safeParse(inputs);
        if (!parsed.success) return setIssue(parsed.error.issues[0]?.message ?? "Review the amounts.");
        setIssue("");
        write.reset();
        preview.mutate({ application, inputs: parsed.data });
      }}>
        <fieldset disabled={busy}>
          <legend>Configuration V{data.version} · Amounts in INR</legend>
          <div className="ctc-grid">
            <label>Calculation method<select value={inputs.mode} onChange={(e) =>
              update({ mode: e.target.value as CTCInputs["mode"], amount: "" })}>
              {Object.entries(modes).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
            </select></label>
            {fields.map(([key, label]) => key === "monthly_professional_tax" && data.automatic_pt
              ? <p key={key}>Professional tax uses the vacancy location.</p>
              : <label key={key}>{label}<input required inputMode="decimal" value={inputs[key]}
                  onChange={(e) => update({ [key]: e.target.value })} /></label>)}
          </div>
          <p>Enter estimated TDS manually. Reimbursements and variable pay are outside regular take-home pay.</p>
          {issue && <p role="alert">{issue}</p>}
          <button type="submit" className="ctc-primary">{preview.isPending ? "Calculating…" : "Calculate"}</button>
          <ErrorNote error={preview.error} />
          {preview.data && <>
            <Breakdown result={preview.data} />
            {can("ctc.save") && <button type="button" className="ctc-primary" onClick={() =>
              write.mutate({ path: "ctc-proposals/", json: {
                application, inputs, reviewed: preview.data, revision: latest?.revision ?? 0,
              } })}>Save calculation</button>}
          </>}
        </fieldset>
      </form>}
    <ErrorNote error={write.error} />
    <h3>Proposal history</h3>
    {!latest && <p>No saved calculations.</p>}
    {data.history.map((row) => <details key={row.id}>
      <summary>Revision {row.revision} · {money(row.snapshot.annual.total_ctc)} · {displayTimestamp(row.created_at)}
        {row.finalized_at ? " · Final" : ""}</summary>
      <Breakdown result={row.snapshot} />
      {row.id === latest?.id && !row.finalized_at && can("ctc.finalize") &&
        <button type="button" disabled={busy || !data.version} onClick={() => {
          if (window.confirm("Finalize saved revision " + row.revision + " at " + money(row.snapshot.annual.total_ctc)
            + "? This locks the proposal. No offer will be sent.")) {
            write.mutate({ path: "ctc-proposals/finalize/", json: { application, proposal: row.id } });
          }
        }}>Finalize saved revision</button>}
    </details>)}
  </>;
}
