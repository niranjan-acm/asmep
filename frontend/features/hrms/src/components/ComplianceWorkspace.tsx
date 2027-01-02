import { useState } from "react";
import { Button, Field, Loading, Notice, PageHeader, Panel, Select, displayTimestamp } from "@platform/ui";
import { saveFile, useCompliance } from "../hooks/useCompliance";
import type { Row } from "../schemas/compliance";
import { ErrorNote, useAccess } from "./common";
import { ComplianceForm, title } from "./ComplianceForm";
import { ComplianceTable } from "./ComplianceTable";
import { PolicyReader } from "./PolicyReader";
import { ComplianceCalendarView } from "./ComplianceCalendarView";

type Props = { title: string; menu: string; resource: string };
const hints: Record<string, string> = {
  "confidential-posh-workflow": "Private reporting. Your case status and evidence are available here. Only assigned committee members can review case details.",
  "employee-grievance": "For confidential POSH matters, use Confidential POSH Workflow.",
  "policy-versions": "Upload a new PDF for review. Each version keeps its own acknowledgement record.",
  "policy-assignment": "Select a published version and audience. Refresh to include newly eligible employees.",
  "my-policies": "Open each document before acknowledging it.",
  "compliance-calendar": "Review deadlines and flag reminders for responsible officers in Compliance Submission.",
  "compliance-renewal": "Recurring dates are scheduled at verification. Set a new due date for custom obligations.",
  "statutory-forms": "Use the same reference to submit a revision. HR can leave employee empty for a company filing.",
  "committee-management": "A second administrator must approve each appointment.",
};

export function ComplianceWorkspace(props: Props) {
  const { me } = useAccess();
  const [company, setCompany] = useState("");
  if (!me) return <Loading />;
  return <CompanyView key={company} {...props} company={company} select={setCompany}
    scope={[me.user.id, me.active_assignment_id].join("/")} />;
}

function CompanyView(props: Props & { company: string; select: (value: string) => void; scope: string }) {
  const { menu, resource, company, scope } = props;
  const { query, write } = useCompliance(scope, resource, menu, company);
  const [form, setForm] = useState<{ op: string; row?: Row }>();
  const data = query.data;
  if (query.isError) return <ErrorNote error={query.error} />;
  if (!data) return <Loading />;
  const busy = write.isPending;
  const retained = menu !== "confidential-posh-workflow" || !write.variables?.payload.id ||
    data.rows.some(row => row.id === write.variables?.payload.id);
  const result = retained ? write.data : undefined;
  const preview = result?.filename === "document.pdf" && (menu.startsWith("policy-") || menu === "my-policies");
  function submit(op: string, payload: Record<string, string>) {
    write.mutate({ op, payload }, { onSuccess: value => {
      setForm(undefined);
      if (value.filename && (op === "export" || !(menu.startsWith("policy-") || menu === "my-policies"))) saveFile(value);
    } });
  }
  function select(op: string, row?: Row) {
    write.reset();
    if (row && ["open", "history", "download"].includes(op) && data?.commands[op]?.length === 1) {
      setForm(undefined);
      submit(op, { id: row.id });
    } else {
      setForm({ op, row });
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  return (
    <div style={{ display: "grid", gap: 16, minWidth: 0, gridTemplateColumns: "minmax(0,1fr)" }}>
      <PageHeader title={props.title} subtitle={hints[menu] ?? "HR Policies & Compliance"}
        actions={<Field label="Company">
          <Select disabled={busy} value={data.company} onChange={e => props.select(e.target.value)}>
            {data.companies.map(([id, label]) => <option key={id} value={id}>{label}</option>)}
          </Select>
        </Field>} />
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        {Object.entries(data.commands).filter(([,fields]) => !fields.includes("id")).map(([op]) =>
          <Button key={op} variant="primary" disabled={busy} onClick={() => select(op)}>{title(op)}</Button>)}
      </div>
      <ErrorNote error={write.error} />
      {form && (!form.row || data.rows.some(row => row.id === form.row?.id)) && <Panel title={title(form.op)}>
        <ComplianceForm key={form.op + form.row?.id} op={form.op} row={form.row} workspace={data}
          submit={values => submit(form.op, values)} busy={busy} cancel={() => { setForm(undefined); write.reset(); }} />
      </Panel>}
      {result && <Panel title={result.history ? "History" : preview ? "Document" : "Completed"}
        actions={<Button onClick={() => write.reset()}>Dismiss</Button>}>
        {result.history?.map((entry, index) =>
          <p key={index}>{displayTimestamp(entry.date)} · {title(entry.action)} {entry.note}</p>)}
        {preview && <PolicyReader file={result} />}
        {!result.history && !preview && <Notice tone="ok">{result.filename ? "Download prepared." : "Saved."}</Notice>}
      </Panel>}
      {menu === "compliance-dashboard" ? (
        <div style={{ display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fit,minmax(190px,1fr))" }}>
          {data.rows.map(row => <Panel key={row.id} title={String(row.title)}><h2>{row.count}</h2></Panel>)}
        </div>
      ) : menu === "compliance-calendar" ? (
        <ComplianceCalendarView data={data} busy={busy} select={select} />
      ) : <ComplianceTable data={data} menu={menu} busy={busy} select={select} />}
    </div>
  );
}
