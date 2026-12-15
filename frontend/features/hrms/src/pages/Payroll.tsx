import { post } from "@platform/api-client";
import { Button, DataTable, Field, Input, Notice, PageHeader, Panel, Select, StatusBadge } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, RequireHr, useAccess } from "../components/common";
import { money, thisMonth } from "../format";
import type { Employee, Payslip } from "../types";

interface GenResult { generated: number; skipped_published: number; errors: { employee_code: string; error: string }[] }
interface Line { name: string; kind: string; calc_type: string; value: string }

export function Payroll() {
  const { isHr, can } = useAccess();
  const [ym, setYm] = useState(thisMonth());
  const [year, month] = ym.split("-").map(Number);
  const slips = useList<Payslip>("payslips", { year, month });
  const [result, setResult] = useState<GenResult | null>(null);
  const [published, setPublished] = useState<number | null>(null);

  const generate = useAction(() => post<GenResult>(`${HR}/payslips/generate/`, { year, month }), ["payslips"]);
  const publish = useAction(() => post<{ published: number }>(`${HR}/payslips/publish/`, { year, month }), ["payslips"]);
  const drafts = (slips.data ?? []).filter((s) => s.status === "draft").length;
  const total = (slips.data ?? []).reduce((a, s) => a + Number(s.net_pay), 0);

  return (
    <RequireHr right="payroll">
      <div className="stack">
        <PageHeader title="Payroll" subtitle="Generate drafts, review them, then publish. Published payslips cannot be changed." actions={
          <Field label="Pay period"><Input type="month" value={ym} onChange={(e) => { setYm(e.target.value); setResult(null); setPublished(null); }} /></Field>
        } />
        <Panel title="Run payroll" actions={<span className="muted">{drafts} draft{drafts === 1 ? "" : "s"} waiting</span>}>
          <div className="stack">
            <ErrorNote error={generate.error ?? publish.error} />
            <p className="muted">Working days with no attendance count as loss of pay. Check attendance and approvals before generating.</p>
            <div className="row">
              {can("payroll.generate") && <Button variant="primary" disabled={generate.isPending} onClick={() => { setPublished(null); generate.mutate(undefined, { onSuccess: setResult }); }}>Generate drafts</Button>}
              {can("payroll.publish") && <Button disabled={drafts === 0 || publish.isPending} onClick={() => confirm(`Publish ${drafts} payslip(s)? Employees will see them immediately.`) && publish.mutate(undefined, { onSuccess: (r) => setPublished(r.published) })}>Publish {drafts || ""} draft{drafts === 1 ? "" : "s"}</Button>}
            </div>
            {result && (
              <Notice tone={result.errors.length ? "warn" : "ok"}>
                Generated {result.generated} draft(s){result.skipped_published ? `, skipped ${result.skipped_published} already published` : ""}.
                {result.errors.map((e) => <div key={e.employee_code}>{e.employee_code}: {e.error}</div>)}
              </Notice>
            )}
            {published !== null && <Notice tone="ok">Published {published} payslip(s).</Notice>}
          </div>
        </Panel>
        <Panel title="Payslips for this period" actions={<b>Total net pay {money(total)}</b>} flush>
          <DataTable
            rows={slips.data ?? []} rowKey={(r) => r.id}
            empty={<p className="empty">No payslips for this period yet. Generate drafts above.</p>}
            columns={[
              { header: "Employee", render: (r) => <span><b>{r.employee_name}</b> <span className="muted">{r.employee_code}</span></span> },
              { header: "Paid days", numeric: true, render: (r) => `${r.paid_days} / ${r.total_days}` },
              { header: "Gross", numeric: true, render: (r) => money(r.gross_earnings) },
              { header: "Deductions", numeric: true, render: (r) => money(r.total_deductions) },
              { header: "Net pay", numeric: true, render: (r) => <b>{money(r.net_pay)}</b> },
              { header: "Status", render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </Panel>
        {isHr && <SalaryStructureForm />}
      </div>
    </RequireHr>
  );
}

function SalaryStructureForm() {
  const employees = useList<Employee>("employees");
  const [emp, setEmp] = useState("");
  const [from, setFrom] = useState(new Date().toLocaleDateString("en-CA"));
  const [basic, setBasic] = useState("");
  const [lines, setLines] = useState<Line[]>([{ name: "HRA", kind: "earning", calc_type: "percent_of_basic", value: "40" }]);
  const [ok, setOk] = useState(false);
  const save = useAction((v: object) => post(`${HR}/salary-structures/`, v), ["salary-structures"]);
  const upd = (i: number, k: keyof Line, v: string) => setLines((ls) => ls.map((l, j) => (j === i ? { ...l, [k]: v } : l)));

  function submit(e: FormEvent) {
    e.preventDefault();
    setOk(false);
    save.mutate({ employee: emp, effective_from: from, basic, components: lines.filter((l) => l.name) }, { onSuccess: () => setOk(true) });
  }

  return (
    <Panel title="Set a salary structure">
      <form className="stack" onSubmit={submit}>
        <ErrorNote error={save.error} />
        {ok && <Notice tone="ok">Salary structure saved. It applies from the effective date.</Notice>}
        <div className="grid-form">
          <Field label="Employee"><Select value={emp} onChange={(e) => setEmp(e.target.value)} required><option value="">Select…</option>{employees.data?.map((e) => <option key={e.id} value={e.id}>{e.full_name} ({e.employee_code})</option>)}</Select></Field>
          <Field label="Effective from"><Input type="date" value={from} onChange={(e) => setFrom(e.target.value)} required /></Field>
          <Field label="Monthly basic (₹)"><Input type="number" min="1" step="0.01" value={basic} onChange={(e) => setBasic(e.target.value)} required /></Field>
        </div>
        <h2>Other components</h2>
        {lines.map((l, i) => (
          <div className="grid-form" key={i}>
            <Field label="Name"><Input value={l.name} onChange={(e) => upd(i, "name", e.target.value)} /></Field>
            <Field label="Type"><Select value={l.kind} onChange={(e) => upd(i, "kind", e.target.value)}><option value="earning">Earning</option><option value="deduction">Deduction</option></Select></Field>
            <Field label="Calculated as"><Select value={l.calc_type} onChange={(e) => upd(i, "calc_type", e.target.value)}><option value="percent_of_basic">% of basic</option><option value="fixed">Fixed amount</option></Select></Field>
            <Field label={l.calc_type === "fixed" ? "Amount (₹)" : "Percent"}><Input type="number" min="0" step="0.01" value={l.value} onChange={(e) => upd(i, "value", e.target.value)} /></Field>
          </div>
        ))}
        <div className="row">
          <Button onClick={() => setLines((ls) => [...ls, { name: "", kind: "earning", calc_type: "fixed", value: "0" }])}>Add component</Button>
          <Button variant="primary" type="submit" disabled={save.isPending}>Save salary structure</Button>
        </div>
      </form>
    </Panel>
  );
}
