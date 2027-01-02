import { localDay } from "@platform/ui";
import { displayDate, displayTimestamp } from "@platform/ui";
import { DateControl } from "@platform/ui";
import { useState, type FormEvent } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { apiFetch, errorMessage, post } from "@platform/api-client";
import { useAccess } from "../components/common";
import { HR } from "../api";
import { profileCommand } from "../schemas/profile";
import { EmployeeProgress } from "./EmployeeProgress";
import "./employee.css";

type Field = {
  key: string;
  kind: string;
  required: boolean;
  nullable: boolean;
  options: [string, string][];
  private: boolean;
};
type Row = { id: string; [k: string]: unknown };
type Data = {
  name: string;
  code: string;
  state: string;
  note: string;
  linked: boolean;
  sections: string[];
  actions: string[];
  transitions: string[];
  fields: Field[];
  rows: Row[];
  single: boolean;
  statement?: string;
};
type Request = {
  operation: string;
  row_id?: string;
  values?: Record<string, string | boolean | null>;
  note?: string;
  file?: File;
};
const labels: Record<string, string> = {
  overview: "Employment",
  contacts: "Emergency contacts",
  other: "Other information",
  submit: "Submit for review",
  return: "Return for correction",
  approve: "Approve",
  activate: "Activate",
  statutory: "Statutory details",
  employee_status: "Status master",
  employment_type_master: "Employment type master",
  project_id: "Project",
  uan: "UAN",
  pan: "PAN",
  ifsc_code: "IFSC",
  annual_ctc: "Annual CTC",
  accepted: "I accept this declaration",
};
const title = (k: string) =>
  labels[k] || k.replace(/[_-]/g, " ").replace(/^./, (x) => x.toUpperCase());
function display(value: unknown, field?: Field): string {
  if (value == null || value === "") return "-";
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T/.test(value)) return displayTimestamp(value);
  if (typeof value === "string" && (field?.kind === "date" || !field)) return displayDate(value);
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object")
    return (
      Object.entries(value)
        .filter(([, v]) => v != null)
        .map(([k, v]) => title(k) + ": " + displayDate(String(v)))
        .join(", ") || "-"
    );
  return field?.options.find(([id]) => String(id) === String(value))?.[1] || String(value);
}

export function EmployeeWorkspace() {
  const { id } = useParams();
  const { me, employee, admin, isHr } = useAccess();
  const [params, setParams] = useSearchParams();
  const section = params.get("section") || "overview";
  const target = id || employee?.id;
  const url = HR + "/employee-profiles/" + target + "/" + encodeURIComponent(section) + "/";
  const client = useQueryClient();
  const key = ["employee-profile", me?.active_assignment_id, target, section];
  const query = useQuery({
    queryKey: key,
    enabled: !!target,
    gcTime: 0,
    queryFn: ({ signal }) => apiFetch<Data>(url, { signal }),
    retry: false,
  });
  const projects = useQuery({
    queryKey: ["hrms", "workspace-projects", me?.active_assignment_id],
    enabled: section === "projects" && isHr,
    retry: false,
    queryFn: async ({ signal }) => {
      const options: [string, string][] = [];
      for (let page = 1; ; page++) {
        const result = await apiFetch<{
          next: string | null;
          results: { id: string; code: string; name: string; is_active: boolean }[];
        }>("/api/v1/pmg/project-masters/?page_size=200&page=" + page, { signal });
        for (const row of result.results)
          if (row.is_active) options.push([row.id, row.code + " · " + row.name]);
        if (!result.next) return options;
      }
    },
  });
  const [editing, setEditing] = useState<string | null>(params.has("edit") ? "overview" : null);
  const [note, setNote] = useState("");
  const [message, setMessage] = useState("");
  const download = useMutation({
    mutationFn: async (row: Row) => {
      const blob = await apiFetch<Blob>(HR + "/documents/" + row.id + "/download/", {
        binary: true,
      });
      const href = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = href;
      a.download = String(row.filename || "document");
      a.click();
      setTimeout(() => URL.revokeObjectURL(href), 1000);
    },
  });
  const op = useMutation({
    mutationFn: async ({ file, ...payload }: Request) => {
      const parsed = profileCommand.safeParse(payload);
      if (!parsed.success) throw new Error(parsed.error.issues[0].message);
      if (file) {
        const body = new FormData();
        body.set("operation", "add");
        body.set("file", file);
        for (const [k, v] of Object.entries(payload.values || {}))
          if (v !== null) body.set(k, String(v));
        return apiFetch(url, { method: "POST", body });
      }
      return post(url, parsed.data);
    },
    onSuccess: async () => {
      setEditing(null);
      setNote("");
      setMessage("Saved successfully.");
      await Promise.all(
        ["employee-profile", "employees", "hrms", "me"].map((k) =>
          client.invalidateQueries({ queryKey: [k] }),
        ),
      );
    },
  });
  if (!target) return <p>No employee linked.</p>;
  if (query.error)
    return (
      <p role="alert">
        {errorMessage(query.error)} <Link to={id ? "/hrms/employees" : "/hrms/profile"}>Back</Link>
      </p>
    );
  if (!query.data) return <p>Loading profile...</p>;
  const d = {
    ...query.data,
    fields: query.data.fields.map((f) =>
      f.key === "project_id" && projects.data
        ? { ...f, kind: "select", options: projects.data }
        : f,
    ),
  };
  const selected = d.rows.find((r) => r.id === editing) || (d.single ? d.rows[0] : undefined);
  const canEdit = d.actions.includes("edit");
  const editingNow = editing !== null && (selected ? canEdit : d.actions.includes("add"));
  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const values: Record<string, string | boolean | null> = {};
    let file: File | undefined;
    for (const f of d.fields) {
      const value = form.get(f.key);
      if (f.kind === "file") {
        if (value instanceof File) file = value;
        continue;
      }
      if (
        selected &&
        !f.private &&
        f.kind !== "checkbox" &&
        String(value ?? "") === String(selected[f.key] ?? "")
      )
        continue;
      if (f.kind === "checkbox") {
        if (selected && Boolean(selected[f.key]) === (value !== null)) continue;
        values[f.key] = value !== null;
        continue;
      }
      if (f.private && !value) continue;
      if (value === "" && !selected && !f.required) continue;
      values[f.key] = !value && f.nullable ? null : String(value ?? "");
    }
    if (selected && Object.keys(values).length === 0) {
      start(null);
      setMessage("No changes to save.");
      return;
    }
    op.mutate({
      operation: selected ? "edit" : "add",
      row_id: selected && section !== "overview" ? selected.id : undefined,
      values,
      file,
    });
  }
  function start(value: string | null) {
    setEditing(value);
    op.reset();
    download.reset();
    setMessage("");
  }
  return (
    <section className="emp-work">
      <header>
        <div>
          <h1>{d.name}</h1>
          <small>
            {d.code} · <b>{title(d.state)}</b>
          </small>
        </div>
        <div className="emp-actions">
          {admin && id && d.state === "active" && (
            <Link to={"/hrms/employees/" + id + "/access"}>
              {d.linked ? "Login and roles" : "Create login"}
            </Link>
          )}
          <Link to={id ? "/hrms/employees" : "/hrms/profile"}>Back</Link>
        </div>
      </header>
      <EmployeeProgress state={d.state} />
      {d.note && <p className="emp-banner">Correction requested: {d.note}</p>}
      <nav aria-label="Employee sections">
        {d.sections.map((k) => (
          <button
            key={k}
            disabled={op.isPending}
            aria-current={section === k ? "page" : undefined}
            onClick={() => {
              if (editingNow && !window.confirm("Discard unsaved changes?")) return;
              start(null);
              setParams({ section: k });
            }}
          >
            {title(k)}
          </button>
        ))}
      </nav>
      <header>
        <h2>{title(section)}</h2>
        {!editingNow && d.actions.includes("add") && (
          <button className="primary" onClick={() => start("")}>
            {section === "documents"
              ? "Upload document"
              : section === "declarations"
                ? "Review and sign"
                : "+ Add"}
          </button>
        )}
      </header>
      {section === "projects" && projects.error && (
        <p>Project list unavailable. Enter an authorized project ID.</p>
      )}
      {message && <p role="status">{message}</p>}
      {download.error && <p role="alert">{errorMessage(download.error)}</p>}
      {op.error && <p role="alert">{errorMessage(op.error)}</p>}
      {editingNow ? (
        <form key={section + editing} onSubmit={save}>
          {d.statement && <p>{d.statement}</p>}
          <div className="emp-grid">
            {d.fields.map((f) => {
              const value = f.private ? "" : String(selected?.[f.key] ?? "");
              const required = f.required && !(selected && f.private);
              return (
                <label key={f.key}>
                  <span className="control-caption">{title(f.key)}</span>
                  {f.kind === "select" ? (
                    <select required={required} name={f.key} defaultValue={value}>
                      <option value="">
                        {!f.options.length && f.key === "language"
                          ? "No Active Languages"
                          : !f.options.length && f.key === "project_id"
                            ? "No Matching Active Projects"
                            : "Select"}
                      </option>
                      {value && !f.options.some(([key]) => key === value) && (
                        <option value={value}>Current selection</option>
                      )}
                      {f.options.map(([key, text]) => (
                        <option key={key} value={key}>
                          {text}
                        </option>
                      ))}
                    </select>
                  ) : f.kind === "checkbox" ? (
                    <input
                      type="checkbox"
                      name={f.key}
                      defaultChecked={!!selected?.[f.key]}
                      required={f.key === "accepted"}
                    />
                  ) : (
                    <DateControl
                      type={f.kind}
                      max={["date_of_birth", "wedding_anniversary", "issue_date", "date_of_joining"].includes(f.key) ||
                        (section === "experience" && ["from_date", "to_date"].includes(f.key))
                        ? localDay() : section === "education" && f.key === "to_year" ? new Date().getFullYear() : undefined}
                      required={required}
                      name={f.key}
                      step={f.kind === "number" ? "any" : undefined}
                      autoComplete={f.private ? "new-password" : "off"}
                      defaultValue={f.kind === "file" ? undefined : value}
                      placeholder={
                        selected && f.private ? "Leave blank to keep existing" : undefined
                      }
                    />
                  )}
                </label>
              );
            })}
          </div>
          <footer className="emp-form-actions">
            <button type="button" disabled={op.isPending} onClick={() => start(null)}>
              Cancel
            </button>
            <button disabled={op.isPending} className="primary">
              {op.isPending ? "Saving..." : d.state === "draft" ? "Save draft" : "Save changes"}
            </button>
          </footer>
        </form>
      ) : (
        <>
          {!d.rows.length && <p>No records yet.</p>}
          {d.rows.map((row) => (
            <article key={row.id}>
              <dl className="emp-grid">
                {Object.entries(row)
                  .filter(([key]) => key !== "id")
                  .map(([key, val]) => (
                    <div key={key}>
                      <dt>{title(key)}</dt>
                      <dd>
                        {display(
                          val,
                          d.fields.find((f) => f.key === key),
                        )}
                      </dd>
                    </div>
                  ))}
              </dl>
              <footer>
                {section === "documents" && isHr && (
                  <button disabled={download.isPending} onClick={() => download.mutate(row)}>
                    Download
                  </button>
                )}
                {canEdit && <button onClick={() => start(row.id)}>Edit</button>}
                {d.actions.includes("delete") && (
                  <button
                    disabled={op.isPending}
                    onClick={() => {
                      if (window.confirm("Deactivate this record?"))
                        op.mutate({ operation: "delete", row_id: row.id });
                    }}
                  >
                    Deactivate
                  </button>
                )}
                {row.verification === "pending" && d.actions.includes("approve") && (
                  <button
                    disabled={op.isPending}
                    onClick={() => op.mutate({ operation: "verify", row_id: row.id })}
                  >
                    Verify
                  </button>
                )}
              </footer>
            </article>
          ))}
          {section === "overview" && d.transitions.length > 0 && (
            <footer>
              {d.transitions.includes("return") && (
                <DateControl
                  aria-label="Correction note"
                  placeholder="Reason for correction"
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                />
              )}
              {d.transitions.map((operation) => (
                <button
                  key={operation}
                  className={operation === "return" ? "" : "primary"}
                  disabled={op.isPending}
                  onClick={() => {
                    if (window.confirm(title(operation) + " for " + d.name + "?"))
                      op.mutate({ operation, note });
                  }}
                >
                  {title(operation)}
                </button>
              ))}
            </footer>
          )}
          {isHr && section === "overview" && d.state === "draft" && (
            <p>Choose a branch, department, designation and grade before submitting.</p>
          )}
        </>
      )}
    </section>
  );
}
