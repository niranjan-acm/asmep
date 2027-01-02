import { useEffect, useState } from "react";
import { displayDate, Button, Field, Input, Notice, PageHeader, Panel, Select } from "@platform/ui";
import { ErrorNote, useAccess } from "./common";
import { usePayroll } from "../hooks/usePayroll";
import type { Row } from "../schemas/payroll";
import { money, thisMonth } from "../format";
import { PayrollForm } from "./PayrollForm";
import { PayrollTable } from "./PayrollTable";

type Props = {title:string; menu:string; resource:string};
const actions:Record<string,[string,string,string,boolean][]> = {
  "payroll-period":[["unopened","open","Open month",false]],
  "monthly-salary":[["open draft","generate","Calculate drafts",false]],
  "payroll-verification":[["draft","review","Complete HR review",false]],
  "payroll-approval":[["reviewed","approve","Approve payroll",true],["approved","publish","Publish payslips",true],
    ["reviewed approved","return","Return for correction",true]],
  "bank-payment":[["published","prepare","Prepare bank batch",false],["payment","bank_file","Download bank file",false]],
  "payroll-closing":[["payment","close","Close payroll",true],["draft reviewed approved","reopen","Reopen for correction",true]],
};
export function PayrollWorkspace({title,menu,resource}:Props) {
  const {me}=useAccess();
  const [company,choose]=useState("");
  const [month,setMonth]=useState(thisMonth);
  const [report,setReport]=useState("Monthly salary");
  const [employee,setEmployee]=useState("");
  const [reason,setReason]=useState("");
  const [reference,setReference]=useState("");
  const [revision,reset]=useState(0);
  const scope=[me?.user.id,me?.active_assignment_id].join("/");
  const {query,write}=usePayroll(scope,resource,menu,month,company,report,employee);
  const data=query.data;
  useEffect(()=>{
    const only=data?.companies[0];
    if(!company && only && data.companies.length===1) choose(only.id);
  },[company,data]);
  const status=data?.status ?? "";
  function send(payload:Row) {
    if(write.isPending || !company || !month) return;
    const operation=String(payload.op);
    if(!["pdf","xlsx","bank_file"].includes(operation) &&
      !confirm("Confirm "+operation.replaceAll("_"," ")+" for "+data?.companies.find(c=>c.id===company)?.name+" ("+month+")?")) return;
    write.mutate(payload,{onSuccess:()=>{reset(n=>n+1);setReason("");setReference("");}});
  }
  function clear() {setEmployee("");setReason("");setReference("");write.reset();}
  return <div className="stack">
    <PageHeader title={title} subtitle="Payroll & Compensation" />
    <div className="grid-2">
      <Field label="Company"><Select disabled={write.isPending} value={company} onChange={e=>{clear();choose(e.target.value);}}>
        <option value="">Choose company</option>{data?.companies.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}
      </Select></Field>
      <Field label="Payroll month"><Input disabled={write.isPending} required type="month" value={month} onChange={e=>{clear();setMonth(e.target.value);}}/></Field>
    </div>
    <ErrorNote error={query.error ?? write.error}/>
    {query.isFetching && <p>Loading payroll…</p>}
    {write.isSuccess && <Notice tone="ok">{write.data.filename ? "Download prepared." : "Saved."}</Notice>}
    {data && company && month && <fieldset disabled={write.isPending || query.isFetching} className="stack" style={{border:0,padding:0,minWidth:0}}>
      {menu==="payroll-dashboard" && <div className="grid-2">
        {[["Employees",data.rows.length],["Exceptions",data.blockers?.length ?? 0],
          ...["gross","deductions","reimbursement","net"].map(key=>[
            key[0]?.toUpperCase()+key.slice(1), money(data.rows.reduce((sum,row)=>sum+Number(row[key]??0),0))
          ])].map(([label,value])=><Panel key={String(label)} title={String(label)}><strong>{value}</strong></Panel>)}
      </div>}
      <Panel title={status.toUpperCase()+" · Run "+(data.version ?? 0)}>
        {data.cutoff && <p>Input cutoff {displayDate(data.cutoff)}</p>}
        {data.totals?.employees != null && <p>{data.totals.employees} employees · Net payable {money(data.totals.net ?? "0")}</p>}
        {data.blockers?.map((msg,i)=><Notice key={i} tone="warn">{msg}</Notice>)}
        {menu==="bank-payment" && status==="published" && <Field label="Batch reference"><Input value={reference} onChange={e=>setReference(e.target.value)}/></Field>}
        {["payroll-approval","payroll-closing"].includes(menu) && <Field label="Reason for return or reopening"><Input value={reason} onChange={e=>setReason(e.target.value)}/></Field>}
        {actions[menu]?.map(([states,op,label,approve])=>states.split(" ").includes(status) && (approve?data.approve:data.add) &&
          <Button key={op} variant="primary" onClick={()=>send({op,reason,reference})}>{label}</Button>)}
      </Panel>
      {menu==="payroll-reports" && <Panel title="Report options">
        <div className="grid-2"><Field label="Register"><Select value={report} onChange={e=>setReport(e.target.value)}>
          {data.reports.map(r=><option key={r}>{r}</option>)}</Select></Field>
        <Field label="Employee"><Select value={employee} onChange={e=>setEmployee(e.target.value)}>
          <option value="">All employees</option>{data.people?.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</Select></Field></div>
        <Button onClick={()=>send({op:"xlsx"})}>Excel</Button> <Button onClick={()=>send({op:"pdf"})}>PDF</Button>
      </Panel>}
      <PayrollForm key={[company,month,revision].join("/")} menu={menu} month={month} data={data} send={send}/>
      <Panel title={title+" · "+data.rows.length}><PayrollTable rows={data.rows} menu={menu} approve={data.approve} send={send}/></Panel>
      {!!data.history?.length && <Panel title="Decision history"><PayrollTable rows={data.history} menu="history" send={send}/></Panel>}
    </fieldset>}
  </div>;
}
