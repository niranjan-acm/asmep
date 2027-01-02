import { useState } from "react";
import { Button, Field, Input, Notice, Select, Textarea } from "@platform/ui";
import { dateFields, validate, type Row, type Workspace } from "../schemas/exitManagement";

import { ExitInterviewForm } from "./ExitInterviewForm";

const labels: Record<string,string> = {
  pdf: "PDF attachment (max 5 MB)", options: "Comma-separated options", type_id: "Separation type",
  submitted: "Submission date", requested: "Requested last day", last: "Final working day",
  waiver: "Days waived", note: "Remarks", days: "Notice days", due_days: "Days before last day",
  service_days: "Minimum service days", ceiling: "Ceiling (0 for none)", management: "Management approval required",
  mandatory: "Mandatory", policy: "Policy", source: "Settlement input", paid: "Payment date",
};

export function title(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1).replaceAll("_", " ");
}

type Props = {
  workspace: Workspace;
  op: string;
  row?: Row;
  busy: boolean;
  submit: (data: Record<string, unknown>) => void;
  cancel: () => void;
};

export function ExitForm({ workspace, op, row, busy, submit, cancel }: Props) {
  const fields = workspace.commands[op] ?? [];
  const [values, setValues] = useState<Record<string, string>>(() => {
    if (!row) return {};
    if (["revise","resubmit"].includes(op)) return Object.fromEntries(Object.entries(row).map(([k,v]) => [k, String(v ?? "")]));
    return { id: row.id };
  });
  const [answers, setAnswers] = useState<Record<string,string>>({});
  const [reading, setReading] = useState(false);
  const [error, setError] = useState("");
  function change(key: string, value: string) {
    setValues(old => ({ ...old, [key]: value }));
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
      submit(fields.includes("answers") ? { ...parsed.data, answers } : parsed.data);
    }}>
      {row && <p><strong>{String(row.title)}</strong> · {row.id.slice(0, 8)}</p>}
      {op === "reject" && workspace.commands.match && row && (
        <p>Reject payment {String(row.reference)} for {String(row.amount)}? Enter the reason in Remarks.
          This voids the entry only. It does not reverse a bank transfer.</p>
      )}
      <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,250px),1fr))" }}>
        {fields.map(field => {
          const key = field.replace("?", "");
          if (key === "id") return null;
          if (key === "answers" && Array.isArray(row?.questions)) return <ExitInterviewForm key={key}
            questions={row.questions} values={answers} update={(id,v) => setAnswers(old => ({ ...old, [id]: v }))} />;
          if (key === "options" && !["single","multiple"].includes(values.question_type ?? "")) return null;
          const options = workspace.choices[key];
          const required = !field.endsWith("?");
          const value = values[key] ?? "";
          const props = { value, required, disabled: busy };
          return (
            <Field key={key} label={(key === "mandatory" && fields.includes("notice") ? "Separation PDF required" : labels[key] ?? title(key)) + (required ? "" : " (optional)")}>
              {options ? (
                <Select {...props} onChange={e => change(key, e.target.value)}>
                  <option value="">{options.length ? "Select..." : "No available records"}</option>
                  {options.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
                </Select>
              ) : key === "pdf" ? (
                <Input type="file" required={required} accept="application/pdf" disabled={busy || reading}
                  onChange={e => attach(e.target.files?.[0])} />
              ) : ["details", "note", "body"].includes(key) ? (
                <Textarea {...props} rows={5} onChange={e => change(key, e.target.value)} />
              ) : (
                <Input {...props} type={dateFields.includes(key) ? "date" : key === "email" ? "email" : "text"}
                  max={["paid","submitted"].includes(key) ? workspace.today : undefined}
                  autoComplete="off" onChange={e => change(key, e.target.value)} />
              )}
            </Field>
          );
        })}
      </div>
      {error && <Notice tone="bad">{error}</Notice>}
      <p>
        <Button type="submit" variant="primary" disabled={busy || reading}>Confirm {title(op)}</Button>{" "}
        <Button disabled={busy} onClick={cancel}>Cancel</Button>
      </p>
    </form>
  );
}
