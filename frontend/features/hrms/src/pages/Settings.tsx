import { post } from "@platform/api-client";
import { Button, Check, DataTable, Field, Input, Notice, PageHeader, Panel, Select, StatusBadge, Tabs, type Column } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, RequireHr } from "../components/common";
import { fmtTime } from "../format";
import type { Company, Device, Named } from "../types";

interface FieldDef { key: string; label: string; type?: "text" | "number" | "time" | "date" | "checkbox" | "company"; initial?: string | boolean }
interface MasterDef { label: string; resource: string; fields: FieldDef[]; columns: string[] }

const MASTERS: Record<string, MasterDef> = {
  departments: { label: "Departments", resource: "departments", columns: ["name", "code"], fields: [{ key: "company", label: "Company", type: "company" }, { key: "name", label: "Name" }, { key: "code", label: "Code" }] },
  designations: { label: "Designations", resource: "designations", columns: ["name", "level"], fields: [{ key: "name", label: "Name" }, { key: "level", label: "Level", type: "number", initial: "1" }] },
  locations: { label: "Locations", resource: "locations", columns: ["name", "city"], fields: [{ key: "company", label: "Company", type: "company" }, { key: "name", label: "Name" }, { key: "city", label: "City" }] },
  shifts: { label: "Shifts", resource: "shifts", columns: ["name", "start_time", "end_time", "grace_minutes"], fields: [{ key: "name", label: "Name" }, { key: "start_time", label: "Starts", type: "time", initial: "09:00" }, { key: "end_time", label: "Ends", type: "time", initial: "18:00" }, { key: "grace_minutes", label: "Grace (minutes)", type: "number", initial: "10" }] },
  "leave-types": { label: "Leave types", resource: "leave-types", columns: ["name", "code", "annual_quota", "is_paid"], fields: [{ key: "name", label: "Name" }, { key: "code", label: "Code" }, { key: "annual_quota", label: "Days per year", type: "number", initial: "0" }, { key: "is_paid", label: "Paid leave", type: "checkbox", initial: true }, { key: "allow_half_day", label: "Allow half days", type: "checkbox", initial: true }] },
  holidays: { label: "Holidays", resource: "holidays", columns: ["date", "name"], fields: [{ key: "company", label: "Company", type: "company" }, { key: "date", label: "Date", type: "date" }, { key: "name", label: "Name" }] },
};

type Row = Record<string, unknown> & { id: string };

function MasterManager({ def }: { def: MasterDef }) {
  const rows = useList<Row>(def.resource);
  const companies = useList<Company>("companies");
  const blank = () => Object.fromEntries(def.fields.map((f) => [f.key, f.initial ?? (f.type === "checkbox" ? false : "")]));
  const [form, setForm] = useState<Record<string, unknown>>(blank());
  const create = useAction((v: object) => post(`${HR}/${def.resource}/`, v), [def.resource]);
  const remove = useAction((id: string) => fetchDelete(`${HR}/${def.resource}/${id}/`), [def.resource]);

  const cols: Column<Row>[] = def.columns.map((c) => ({
    header: c.replace(/_/g, " "),
    render: (r) => (typeof r[c] === "boolean" ? (r[c] ? "Yes" : "No") : String(r[c] ?? "—")),
  }));
  cols.push({ header: "", render: (r) => <Button small variant="danger" onClick={() => confirm("Remove this record? Records in use are only deactivated.") && remove.mutate(r.id)}>Remove</Button> });

  function submit(e: FormEvent) {
    e.preventDefault();
    const body = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== ""));
    create.mutate(body, { onSuccess: () => setForm(blank()) });
  }

  return (
    <div className="stack">
      <Panel flush>
        <ErrorNote error={remove.error} />
        <DataTable rows={rows.data ?? []} rowKey={(r) => r.id} columns={cols} empty={<p className="empty">Nothing added yet.</p>} />
      </Panel>
      <Panel title={`Add to ${def.label.toLowerCase()}`}>
        <form className="stack" onSubmit={submit}>
          <ErrorNote error={create.error} />
          <div className="grid-form">
            {def.fields.map((f) => f.type === "checkbox" ? (
              <Check key={f.key} label={f.label} checked={!!form[f.key]} onChange={(e) => setForm({ ...form, [f.key]: e.target.checked })} />
            ) : f.type === "company" ? (
              <Field key={f.key} label={f.label}>
                <Select value={String(form[f.key] ?? "")} onChange={(e) => setForm({ ...form, [f.key]: e.target.value })} required>
                  <option value="">Select…</option>{companies.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </Select>
              </Field>
            ) : (
              <Field key={f.key} label={f.label}><Input type={f.type ?? "text"} value={String(form[f.key] ?? "")} onChange={(e) => setForm({ ...form, [f.key]: e.target.value })} required={f.key !== "city"} /></Field>
            ))}
          </div>
          <div><Button variant="primary" type="submit" disabled={create.isPending}>Add</Button></div>
        </form>
      </Panel>
    </div>
  );
}

import { apiFetch } from "@platform/api-client";
const fetchDelete = (path: string) => apiFetch<null>(path, { method: "DELETE" });

function Devices() {
  const devices = useList<Device>("biometric-devices");
  const [name, setName] = useState("");
  const [key, setKey] = useState<string | null>(null);
  const create = useAction((v: object) => post<Device & { api_key: string }>(`${HR}/biometric-devices/`, v), ["biometric-devices"]);
  return (
    <div className="stack">
      <Panel flush>
        <DataTable rows={devices.data ?? []} rowKey={(r) => r.id} empty={<p className="empty">No devices registered.</p>} columns={[
          { header: "Name", render: (r) => <b>{r.name}</b> },
          { header: "Last seen", render: (r) => (r.last_seen_at ? fmtTime(r.last_seen_at) : "Never") },
          { header: "Status", render: (r) => <StatusBadge status={r.is_active ? "active" : "closed"} /> },
        ]} />
      </Panel>
      <Panel title="Register a biometric device">
        <form className="stack" onSubmit={(e) => { e.preventDefault(); create.mutate({ name }, { onSuccess: (d) => { setKey(d.api_key); setName(""); } }); }}>
          <ErrorNote error={create.error} />
          {key && <Notice tone="warn">Copy this key now. It is shown only once: <b>{key}</b><br />The device sends it in the <code>X-Device-Key</code> header to <code>/api/v1/hrms/biometric/punches/</code>.</Notice>}
          <Field label="Device name"><Input value={name} onChange={(e) => setName(e.target.value)} required /></Field>
          <div><Button variant="primary" type="submit" disabled={create.isPending}>Register device</Button></div>
        </form>
      </Panel>
    </div>
  );
}

export function Settings() {
  const [tab, setTab] = useState<string>("departments");
  const items = [...Object.entries(MASTERS).map(([value, d]) => ({ value, label: d.label })), { value: "devices", label: "Biometric devices" }];
  return (
    <RequireHr>
      <div className="stack">
        <PageHeader title="Settings" subtitle="Company structure, shifts, leave rules, holidays and biometric devices." />
        <Tabs value={tab} onChange={setTab} items={items} />
        {tab === "devices" ? <Devices /> : <MasterManager key={tab} def={MASTERS[tab]} />}
      </div>
    </RequireHr>
  );
}

export type { Named };
