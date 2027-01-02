import { useState } from "react";
import { Button, Field, Loading, Notice, PageHeader, Panel, Select, displayTimestamp } from "@platform/ui";
import { saveFile, useExitManagement } from "../hooks/useExitManagement";
import type { Row } from "../schemas/exitManagement";
import { ErrorNote, useAccess } from "./common";
import { ExitForm, title } from "./ExitForm";
import { ExitTable } from "./ExitTable";
import { ExitCharts } from "./ExitCharts";
import { SettlementBreakdown } from "./SettlementBreakdown";

type Props = { title: string; menu: string; resource: string };
const hints: Record<string,string> = {
  "resignation": "Save your draft, check the notice dates and submit for approval.",
  "resignation-approval": "Review manager recommendations, then confirm the final working day.",
  "notice-period-waiver": "Enter a revised last working day and the number of shortfall days to waive.",
  "final-settlement": "Approve inputs first. Calculate after departure and clearance. Revise if inputs change.",
  "exit-document-template": "Available fields include {employee}, {company}, {joining}, {last} and {reference}.",
  "settlement-payment": "A second approver can match or reject a pending entry. Rejection voids the entry and keeps its reference reserved.",
  "employee-account-closure": "Process due accounts after the last working day. Reassign direct reports first.",
  "exit-reports": "Filter by case creation date. Upcoming exits use last working day. Exit totals default to year to date.",
};

export function ExitWorkspace(props: Props) {
  const { me } = useAccess();
  const [company, setCompany] = useState("");
  if (!me) return <Loading />;
  return <CompanyView key={company} {...props} company={company} select={setCompany}
    scope={[me.user.id, me.active_assignment_id].join("/")} />;
}

function CompanyView(props: Props & { company: string; select: (value: string) => void; scope: string }) {
  const { menu, resource, company, scope } = props;
  const { query, write } = useExitManagement(scope, resource, menu, company);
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
    if (row && ["breakdown", "history", "download"].includes(op) && data?.commands[op]?.length === 1) {
      setForm(undefined);
      submit(op, { id: row.id });
    } else {
      setForm({ op, row });
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  return (
    <div style={{ display: "grid", gap: 16, minWidth: 0, gridTemplateColumns: "minmax(0,1fr)" }}>
      <PageHeader title={props.title} subtitle={hints[menu] ?? "Exit and Final Settlement"}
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
        <ExitForm key={form.op + form.row?.id} op={form.op} row={form.row} workspace={data}
          submit={values => submit(form.op, values)} busy={busy} cancel={() => { setForm(undefined); write.reset(); }} />
      </Panel>}
      {result && <Panel title={result.history ? "History" : result.items ? "Settlement components" : "Completed"}
        actions={<Button onClick={() => write.reset()}>Dismiss</Button>}>
        {result.history?.map((entry, index) =>
          <p key={index}>{displayTimestamp(entry.date)} · {title(entry.action)} · {entry.actor} {entry.note}</p>)}
        {result.items && <SettlementBreakdown items={result.items} />}
        {!result.history && !result.items && <Notice tone="ok">{result.filename ? "Download prepared." : "Saved."}</Notice>}
      </Panel>}
      {menu === "exit-dashboard" && <ExitCharts data={data} />}
      <div style={{ overflowX: "auto" }}><ExitTable data={data} menu={menu} busy={busy} select={select} /></div>
    </div>
  );
}
