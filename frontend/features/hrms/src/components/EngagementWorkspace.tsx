import { useState } from "react";
import { Button, Field, Loading, Notice, PageHeader, Panel, Select, displayTimestamp } from "@platform/ui";
import { saveFile, useEngagement } from "../hooks/useEngagement";
import type { Row } from "../schemas/engagement";
import { ErrorNote, useAccess } from "./common";
import { EngagementForm, title } from "./EngagementForm";
import { EngagementTable } from "./EngagementTable";
import { EngagementCharts } from "./EngagementCharts";
import { EngagementCalendarView } from "./EngagementCalendarView";

type Props = { title: string; menu: string; resource: string };
const hints: Record<string,string> = {
  "annual-budgets": "Create the year, add lines, then allocate each line before submission.",
  "monthly-budget-allocation": "Enter twelve amounts in financial year order. The sum must equal the annual line.",
  "engagement-policy": "Configure the financial year, budget ceiling and minimum anonymous survey group.",
  "engagement-calendar": "Select a day to show its events. Numbers in brackets show the event count.",
  "birthdays-work-anniversaries": "Choose Preferences to opt in. Your birth year is never shown.",
  "surveys-polls": "Anonymous surveys require structured answers and a minimum response count.",
  "suggestion-box": "Use the confidential workflow for POSH matters. Anonymous suggestions have no personal tracking.",
  "expenses": "Upload a PDF invoice. Payment references record external payments.",
  "engagement-reports": "Select Export and choose a report. Filters depend on the selected report.",
};

export function EngagementWorkspace(props: Props) {
  const { me } = useAccess();
  const [company, setCompany] = useState("");
  if (!me) return <Loading />;
  return <CompanyView key={company} {...props} company={company} select={setCompany}
    scope={[me.user.id, me.active_assignment_id].join("/")} />;
}

function CompanyView(props: Props & { company: string; select: (value: string) => void; scope: string }) {
  const { menu, resource, company, scope } = props;
  const { query, write } = useEngagement(scope, resource, menu, company);
  const [form, setForm] = useState<{ op: string; row?: Row }>();
  const data = query.data;
  if (query.isError) return <ErrorNote error={query.error} />;
  if (!data) return <Loading />;
  const busy = write.isPending;
  const result = write.data;
  function submit(op: string, payload: Record<string, unknown>) {
    write.mutate({ op, payload }, { onSuccess: value => {
      setForm(undefined);
      if (value.filename) saveFile(value);
    } });
  }
  function select(op: string, row?: Row) {
    write.reset();
    if (row && ["results", "certificate", "history", "download"].includes(op) && data?.commands[op]?.length === 1) {
      setForm(undefined);
      submit(op, { id: row.id });
    } else {
      setForm({ op, row });
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  return (
    <div style={{ display: "grid", gap: 16, minWidth: 0, gridTemplateColumns: "minmax(0,1fr)" }}>
      <PageHeader title={props.title} subtitle={hints[menu] ?? "Employee Engagement"}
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
        <EngagementForm key={form.op + form.row?.id} op={form.op} row={form.row} workspace={data}
          submit={values => submit(form.op, values)} busy={busy} cancel={() => { setForm(undefined); write.reset(); }} />
      </Panel>}
      {result && <Panel title={result.history ? "History" : result.results ? "Results" : "Completed"}
        actions={<Button onClick={() => write.reset()}>Dismiss</Button>}>
        {result.history?.map((entry, index) =>
          <p key={index}>{displayTimestamp(entry.date)} · {title(entry.action)} · {entry.actor} {entry.note}</p>)}
        {result.results?.map((q,i) => <div key={i}><strong>{q.question}</strong>{Object.entries(q.counts).map(([answer,count]) => <p key={answer}>{answer} · {count}</p>)}</div>)}
        {!result.history && !result.results && <Notice tone="ok">{result.filename ? "Download prepared." : "Saved."}</Notice>}
      </Panel>}
      {menu === "engagement-dashboard" ? <EngagementCharts data={data} /> :
        menu === "engagement-calendar" ? <EngagementCalendarView data={data} /> :
        <EngagementTable data={data} menu={menu} busy={busy} select={select} />}
    </div>
  );
}
