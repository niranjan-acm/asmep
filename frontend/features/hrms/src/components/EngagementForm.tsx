import { useState } from "react";
import { Button, Field, Input, Notice, Select, Textarea } from "@platform/ui";
import { dateFields, validate, type Row, type Workspace } from "../schemas/engagement";

import { EngagementAllocationGrid } from "./EngagementAllocationGrid";
import { EngagementSurveyResponse } from "./EngagementSurveyResponse";

const labels: Record<string, string> = {
  financial_year: "Financial year starting", pdf: "PDF attachment (max 5 MB)", value: "Audience target", rate: "Payroll percentage (0 for fixed base)",
  reserve: "Contingency %", base: "Base amount (ignored with rate)", month: "Financial year start month (1 to 12)",
  minimum: "Anonymous survey minimum (at least 3)", ceiling: "Budget ceiling (0 for no ceiling)",
  payroll: "Annual payroll CTC", options: "Options separated by commas", price: "Unit price or payroll %",
  score: "Rating (1 to 5)", note: "Remarks", details: "Description", billed: "Invoice date", paid: "Payment date",
  incurred: "Expense date", deadline: "Registration deadline", birthday: "Share my birthday",
  anniversary: "Share my work anniversary", frequency: "Occurrences per year", quantity: "Quantity (1 if unused)",
  kind: "Event type", start_time: "Start in company time", end_time: "End in company time",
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

export function EngagementForm({ workspace, op, row, busy, submit, cancel }: Props) {
  const fields = workspace.commands[op] ?? [];
  const [values, setValues] = useState<Record<string, string>>(() => {
    if (!row) return {};
    if (["edit","adjust","change","allocate"].includes(op)) return Object.fromEntries(Object.entries(row).map(([k,v]) => [k, String(v ?? "")]));
    return { id: row.id };
  });
  const [answers, setAnswers] = useState<Record<string,string>>({});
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
      submit(fields.includes("answers") ? { ...parsed.data, answers } : parsed.data);
    }}>
      {row && <p><strong>{String(row.title)}</strong> · {row.id.slice(0, 8)}</p>}
      {op === "question" && <p>Use comma-separated options for single and multiple choice questions.</p>}
      {values.anonymous === "Yes" && <p>Keep identifying details out of your submission.</p>}
      <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,250px),1fr))" }}>
        {fields.map(field => {
          const key = field.replace("?", "");
          if (key === "id") return null;
          if (key === "months") return <EngagementAllocationGrid key={key} start={String(row?.start)}
            amount={Number(row?.amount)} value={values.months ?? ""} update={v => change(key,v)} />;
          if (key === "answers" && Array.isArray(row?.questions)) return <EngagementSurveyResponse key={key}
            questions={row.questions} values={answers} update={(id,v) => setAnswers(old => ({ ...old, [id]: v }))} />;
          if (key === "options" && !["single","multiple"].includes(values.question_type ?? "")) return null;
          if (key === "value" && (!values.scope || values.scope === "company")) return null;
          const choiceKey = key === "value" ? values.scope ?? "" : key;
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
              ) : ["details", "note", "feedback", "response"].includes(key) ? (
                <Textarea {...props} rows={5} onChange={e => change(key, e.target.value)} />
              ) : (
                <Input {...props} type={dateFields.includes(key) ? "date" : ["deadline","start_time","end_time"].includes(key) ? "datetime-local" : "text"}
                  max={["paid","billed","incurred"].includes(key) ? workspace.today : undefined}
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
