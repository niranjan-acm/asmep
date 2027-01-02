import { displayDate } from "@platform/ui";
import { apiFetch, patch, post } from "@platform/api-client";
import {
  Button,
  Check,
  DataTable,
  Field,
  Input,
  Notice,
  PageHeader,
  Panel,
  Select,
  StatusBadge,
  Tabs,
  type Column,
} from "@platform/ui";
import { useRef, useState, type FormEvent } from "react";

import { HR, useAction, useList } from "../api";
import { ErrorNote, RequireHr } from "../components/common";
import { fmtTime } from "../format";
import { masterSchema } from "../schemas/master";
import type { Named } from "../types";

interface FieldDef {
  key: string;
  label: string;
  type?: "text" | "number" | "time" | "date" | "checkbox" | "company" | "location";
  optional?: boolean;
  step?: number;
  initial?: string | boolean;
}
interface MasterDef {
  label: string;
  resource: string;
  fields: FieldDef[];
  columns: string[];
}

const MASTERS: Record<string, MasterDef> = {
  departments: {
    label: "Departments",
    resource: "departments",
    columns: ["name", "code"],
    fields: [
      { key: "company", label: "Company", type: "company" },
      { key: "name", label: "Name" },
      { key: "code", label: "Code" },
    ],
  },
  designations: {
    label: "Designations",
    resource: "designations",
    columns: ["name", "level"],
    fields: [
      { key: "name", label: "Name" },
      { key: "level", label: "Level", type: "number", initial: "1" },
    ],
  },
  locations: {
    label: "Locations",
    resource: "locations",
    columns: ["name", "city"],
    fields: [
      { key: "company", label: "Company", type: "company" },
      { key: "name", label: "Name" },
      { key: "city", label: "City", optional: true },
      { key: "state", label: "State", optional: true },
      { key: "address", label: "Address", optional: true },
      { key: "country", label: "Country code", initial: "IN" },
    ],
  },
  shifts: {
    label: "Shifts",
    resource: "shifts",
    columns: ["name", "start_time", "end_time", "grace_minutes"],
    fields: [
      { key: "name", label: "Name" },
      { key: "start_time", label: "Starts", type: "time", initial: "09:00" },
      { key: "end_time", label: "Ends", type: "time", initial: "18:00" },
      { key: "grace_minutes", label: "Grace (minutes)", type: "number", initial: "10" },
      { key: "full_day_minutes", label: "Full day (minutes)", type: "number", initial: "480" },
      { key: "half_day_minutes", label: "Half day (minutes)", type: "number", initial: "240" },
    ],
  },
  "leave-types": {
    label: "Leave types",
    resource: "leave-types",
    columns: ["name", "code", "annual_quota", "is_paid"],
    fields: [
      { key: "name", label: "Name" },
      { key: "code", label: "Code" },
      { key: "annual_quota", label: "Days per year", step: 0.1, type: "number", initial: "0" },
      { key: "is_paid", label: "Paid leave", type: "checkbox", initial: true },
      { key: "allow_half_day", label: "Allow half days", type: "checkbox", initial: true },
      { key: "carry_forward", label: "Carry forward", type: "checkbox" },
      {
        key: "max_carry_forward",
        label: "Maximum carry forward",
        type: "number",
        step: 0.1,
        initial: "0",
      },
    ],
  },
  holidays: {
    label: "Holidays",
    resource: "holidays",
    columns: ["date", "name"],
    fields: [
      { key: "company", label: "Company", type: "company" },
      { key: "date", label: "Date", type: "date" },
      { key: "name", label: "Name" },
      { key: "is_optional", label: "Optional holiday", type: "checkbox" },
    ],
  },
  devices: {
    label: "Biometric devices",
    resource: "biometric-devices",
    columns: ["name", "serial_number", "last_seen_at"],
    fields: [
      { key: "name", label: "Device name" },
      { key: "serial_number", label: "Serial number", optional: true },
      { key: "location", label: "Location", type: "location", optional: true },
    ],
  },
};

type Row = Record<string, unknown> & { id: string; name: string; api_key?: string };

function MasterManager({ def }: { def: MasterDef }) {
  const device = def.resource === "biometric-devices";
  const active = def.resource !== "holidays";
  const fields: FieldDef[] = [...def.fields];
  const rows = useList<Row>(def.resource);
  const companies = useList<Named>(
    "companies",
    {},
    fields.some((f) => f.type === "company"),
  );
  const locations = useList<Named>("locations", {}, device);
  const [editing, setEditing] = useState<Row | null>(null);
  const [form, setForm] = useState<Record<string, string | boolean>>({});
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [apiKey, setApiKey] = useState("");
  const editor = useRef<HTMLDivElement>(null);
  if (active && editing) fields.push({ key: "is_active", label: "Active", type: "checkbox" });
  const url = HR + "/" + def.resource + "/";
  const save = useAction(
    ({ id, body }: { id?: string; body: object }) =>
      id ? patch<Row>(url + id + "/", body) : post<Row>(url, body),
    [def.resource],
  );
  const remove = useAction(
    (id: string) => apiFetch<null>(url + id + "/", { method: "DELETE" }),
    [def.resource],
  );

  function select(row: Row | null) {
    setEditing(row);
    setForm({});
    setError("");
    setMessage("");
    setApiKey("");
    save.reset();
    remove.reset();
    if (row)
      requestAnimationFrame(() => {
        editor.current?.scrollIntoView({ block: "nearest" });
        editor.current?.querySelector<HTMLInputElement>("input")?.focus({ preventScroll: true });
      });
  }

  function initial(field: FieldDef) {
    const value = editing ? editing[field.key] : field.initial;
    if (field.type === "checkbox") return Boolean(value);
    return String(value ?? "");
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    const body: Record<string, unknown> = {};
    for (const field of fields) {
      const value = form[field.key] ?? initial(field);
      if (editing && value === initial(field)) continue;
      body[field.key] = field.type === "location" && value === "" ? null : value;
    }
    const parsed = masterSchema.safeParse(body);
    if (!parsed.success) {
      setError(parsed.error.issues[0].message);
      return;
    }
    setError("");
    setMessage("");
    save.mutate(
      { id: editing?.id, body: parsed.data },
      {
        onSuccess: (result) => {
          select(null);
          setMessage(result.name + (editing ? " updated." : " added."));
          setApiKey(result.api_key ?? "");
        },
      },
    );
  }

  const busy = save.isPending || remove.isPending;
  const cols: Column<Row>[] = def.columns.map((key) => ({
    header: key.replace(/_/g, " "),
    render: (row) =>
      key === "last_seen_at"
        ? row[key]
          ? fmtTime(String(row[key]))
          : "Never"
        : typeof row[key] === "boolean"
          ? row[key]
            ? "Yes"
            : "No"
          : displayDate(String(row[key] ?? "")),
  }));
  if (active)
    cols.push({
      header: "Status",
      render: (row) => <StatusBadge status={row.is_active ? "active" : "inactive"} />,
    });
  cols.push({
    header: "Actions",
    render: (row) => (
      <div className="row">
        <Button small disabled={busy} onClick={() => select(row)}>
          Edit
        </Button>
        {!device && (!active || !!row.is_active) && (
          <Button
            small
            variant="danger"
            disabled={busy || !!editing}
            onClick={() => {
              if (confirm((active ? "Deactivate " : "Remove ") + row.name + "?")) {
                setMessage("");
                remove.mutate(row.id);
              }
            }}
          >
            {active ? "Deactivate" : "Remove"}
          </Button>
        )}
      </div>
    ),
  });

  return (
    <div className="stack">
      {message && <Notice tone="ok">{message}</Notice>}
      {apiKey && (
        <Notice tone="warn">
          Copy this device key now. It is shown only once. <b>{apiKey}</b>
          <br />
          Use the <code>X-Device-Key</code> header at <code>/api/v1/hrms/biometric/punches/</code>.
        </Notice>
      )}
      <Panel flush>
        <ErrorNote error={rows.error ?? remove.error} />
        <DataTable
          rows={rows.data ?? []}
          rowKey={(r) => r.id}
          columns={cols}
          empty={<p className="empty">Nothing added yet.</p>}
        />
      </Panel>
      <div ref={editor}>
        <Panel
          title={
            editing
              ? "Edit " + editing.name
              : device
                ? "Register a biometric device"
                : "Add to " + def.label.toLowerCase()
          }
        >
          <form className="stack" onSubmit={submit}>
            <ErrorNote error={save.error ?? companies.error ?? locations.error} />
            {error && <Notice tone="bad">{error}</Notice>}
            <div className="grid-form">
              {fields.map((f) => {
                const value = form[f.key] ?? initial(f);
                function update(next: string | boolean) {
                  setForm((prev) => ({ ...prev, [f.key]: next }));
                  setMessage("");
                  setError("");
                }
                if (f.type === "checkbox")
                  return (
                    <Check
                      key={f.key}
                      label={f.label}
                      disabled={busy}
                      checked={!!value}
                      onChange={(e) => update(e.target.checked)}
                    />
                  );
                if (f.type === "company" || f.type === "location") {
                  const choices = f.type === "company" ? companies : locations;
                  return (
                    <Field key={f.key} label={f.label}>
                      <Select
                        value={String(value)}
                        disabled={busy}
                        required={!f.optional}
                        onChange={(e) => update(e.target.value)}
                      >
                        <option value="">{f.optional ? "None" : "Select..."}</option>
                        {choices.data?.map((r) => (
                          <option key={r.id} value={r.id}>
                            {r.name}
                          </option>
                        ))}
                      </Select>
                    </Field>
                  );
                }
                return (
                  <Field key={f.key} label={f.label}>
                    <Input
                      type={f.type ?? "text"}
                      value={String(value)}
                      required={!f.optional}
                      disabled={busy}
                      min={f.type === "number" ? 0 : undefined}
                      step={f.type === "time" ? 1 : f.step}
                      onChange={(e) => update(e.target.value)}
                    />
                  </Field>
                );
              })}
            </div>
            <div className="row">
              <Button
                variant="primary"
                type="submit"
                disabled={
                  busy ||
                  (!!editing && !fields.some((f) => (form[f.key] ?? initial(f)) !== initial(f)))
                }
              >
                {save.isPending
                  ? "Saving..."
                  : editing
                    ? "Save changes"
                    : device
                      ? "Register device"
                      : "Add"}
              </Button>
              {editing && (
                <Button disabled={busy} onClick={() => select(null)}>
                  Cancel
                </Button>
              )}
            </div>
          </form>
        </Panel>
      </div>
    </div>
  );
}

export function LeaveMaster({resource}: {resource: "leave-types" | "holidays"}) {
  return <RequireHr><div className="stack">
    <PageHeader title={resource === "holidays" ? "Holiday Calendar" : "Leave Type Master"}/>
    <MasterManager key={resource} def={MASTERS[resource]}/>
  </div></RequireHr>;
}

export function Shifts() {
  return (
    <RequireHr>
      <div className="stack">
        <PageHeader title="Shifts" />
        <MasterManager def={MASTERS.shifts} />
      </div>
    </RequireHr>
  );
}

export function Settings() {
  const [tab, setTab] = useState<string>("departments");
  const items = Object.entries(MASTERS).map(([value, d]) => ({ value, label: d.label }));
  return (
    <RequireHr>
      <div className="stack">
        <PageHeader
          title="Settings"
          subtitle="Company structure, shifts, leave rules, holidays and biometric devices."
        />
        <Tabs value={tab} onChange={setTab} items={items} />
        <MasterManager key={tab} def={MASTERS[tab]} />
      </div>
    </RequireHr>
  );
}

export type { Named };
