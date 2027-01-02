import { useState } from "react";
import { Button, Field, Input, Notice, Select, Textarea } from "@platform/ui";
import { dateFields, validate, type Row, type Workspace } from "../schemas/compliance";

const labels: Record<string, string> = {
  pdf: "PDF document (up to 5 MB)", days: "Days to acknowledge", value: "Audience target",
  respondent: "Respondent employee code", note: "Details", incident: "Incident date",
  incident_id: "Incident", template_id: "Notice template", joining: "Completed joining form",
  role: "Committee role", member: "Committee member", kind: "Type", due: "Due date",
  reference: "Filing reference", receipt: "Receipt reference", effective: "Effective date",
};

export function title(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1).replaceAll("_", " ");
}

type Props = {
  workspace: Workspace;
  op: string;
  row?: Row;
  busy: boolean;
  submit: (data: Record<string, string>) => void;
  cancel: () => void;
};

export function ComplianceForm({ workspace, op, row, busy, submit, cancel }: Props) {
  const fields = workspace.commands[op] ?? [];
  const [values, setValues] = useState<Record<string, string>>(() => {
    if (!row) return {};
    if (op === "edit") return Object.fromEntries(Object.entries(row).map(([k,v]) => [k, String(v ?? "")]));
    return { id: row.id, digest: String(row.digest ?? "") };
  });
  const [reading, setReading] = useState(false);
  const [error, setError] = useState("");
  function change(key: string, value: string) {
    setValues(old => ({ ...old, [key]: value, ...(key === "scope" ? { value: "" } : {}) }));
    setError("");
  }
  function attach(file?: File) {
    change("pdf", "");
    if (!file) return;
    if (file.size > 5242880) return setError("Choose a PDF up to 5 MB.");
    const reader = new FileReader();
    setReading(true);
    reader.onload = () => change("pdf", String(reader.result).split(",")[1] ?? "");
    reader.onerror = () => setError("Could not read the selected file.");
    reader.onloadend = () => setReading(false);
    reader.readAsDataURL(file);
  }
  return (
    <form onSubmit={event => {
      event.preventDefault();
      const parsed = validate(fields, values);
      if (!parsed.success) return setError(parsed.error.issues[0]?.message ?? "Check your entries.");
      submit(parsed.data as Record<string, string>);
    }}>
      {row && <p><strong>{String(row.title)}</strong> · {row.id.slice(0, 8)}</p>}
      {op === "acknowledge" && <p>I have read and acknowledge this version.</p>}
      <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,250px),1fr))" }}>
        {fields.map(field => {
          const key = field.replace("?", "");
          if (["id", "digest"].includes(key)) return null;
          if (key === "value" && (!values.scope || values.scope === "company")) return null;
          const choiceKey = key === "value" ? values.scope ?? "" :
            ["member", "evidence"].includes(key) ? key + ":" + row?.id : key;
          const options = workspace.choices[choiceKey];
          const required = !field.endsWith("?") || key === "value";
          const value = values[key] ?? "";
          const props = { value, required, disabled: busy };
          return (
            <Field key={key} label={(labels[key] ?? title(key)) + (required ? "" : " (optional)")}>
              {options ? (
                <Select {...props} onChange={e => change(key, e.target.value)}>
                  <option value="">{options.length ? "Select..." : "No available records"}</option>
                  {options.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
                </Select>
              ) : key === "pdf" ? (
                <Input type="file" required={required} accept="application/pdf" disabled={busy || reading}
                  onChange={e => attach(e.target.files?.[0])} />
              ) : ["template", "note"].includes(key) ? (
                <Textarea {...props} rows={5} onChange={e => change(key, e.target.value)} />
              ) : (
                <Input {...props} type={dateFields.includes(key) ? "date" : key === "days" ? "number" : "text"}
                  min={key === "days" ? 1 : undefined} max={key === "incident" ? workspace.today : undefined}
                  autoComplete="off" onChange={e => change(key, e.target.value)} />
              )}
            </Field>
          );
        })}
      </div>
      {error && <Notice tone="bad">{error}</Notice>}
      <p>
        <Button type="submit" variant="primary" disabled={busy || reading}>Confirm {op}</Button>{" "}
        <Button disabled={busy} onClick={cancel}>Cancel</Button>
      </p>
    </form>
  );
}
