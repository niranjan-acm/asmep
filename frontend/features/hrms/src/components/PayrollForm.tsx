import { displayDate, Button, Field, Input, Notice, Panel, Select } from "@platform/ui";
import { useState, type FormEvent } from "react";
import type { Line, Row, Workspace } from "../schemas/payroll";

type Props = { menu: string; month: string; data: Workspace; send: (payload: Row) => void };
export const inputs = ["variable-earnings", "bonus-incentives", "loans-advances", "reimbursement", "other-deductions", "payroll-encashment", "arrears"];
export const salaries = ["salary-revisions", "ctc"];
export const masters = ["salary-component-master", "salary-structure-template", "payroll-policy", "payroll-calendar",
  "statutory-configuration", "tax-configuration", "overtime-rate-master", "deduction-rules", "loan-advance-type",
  "reimbursement-category", "bonus-incentive-type", "bank-payment-configuration"];

export function PayrollForm({menu, month, data, send}: Props) {
  const [person, setPerson] = useState("");
  const [source, setSource] = useState("manual");
  const [lines, setLines] = useState<Line[]>([]);
  const salary = salaries.includes(menu);
  const master = masters.includes(menu);
  const loan = menu === "loans-advances";
  const cash = menu === "payroll-encashment";
  const policy = menu === "payroll-policy";
  const template = menu === "salary-structure-template";
  const rate = ["statutory-configuration","tax-configuration","deduction-rules"].includes(menu);
  const component = menu === "salary-component-master";
  if (!data.add || !(salary || master || inputs.includes(menu))) return null;
  if (!master && !salary && !["open","draft"].includes(data.status ?? "")) {
    return <Notice>Open this month in Payroll Period before posting entries.</Notice>;
  }
  const input = (name:string, label:string, type="text", value?:string, required=true) =>
    <Field label={label}><Input name={name} type={type} required={required} defaultValue={value}
      min={type === "number" ? "0" : undefined} step={type === "number" ? "0.01" : undefined}/></Field>;
  function update(index:number, changes:Partial<Line>) {
    setLines(current => current.map((line,i) => i===index ? {...line,...changes} : line));
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    const employees = new FormData(event.currentTarget).getAll("employees");
    send({...values, employees, op: master ? "rule" : salary ? "salary" : "input", components: source==="manual" ? lines : []});
  }
  return <Panel title={master ? "New effective version" : salary ? "Propose salary" : "Submit for approval"}>
    <form className="stack" onSubmit={submit}>
      {policy && <Notice>Monthly INR payroll uses calendar days. Record Finance sign-off on applicable rates, exclusions and rounding before activation.</Notice>}
      {menu==="bank-payment-configuration" && <Notice>Standard Excel payment register only. Confirm the bank layout before use.</Notice>}
      {source==="ctc" && <Notice>Import fixed monthly earnings from the finalized offer. Review deductions separately.</Notice>}
      <div className="grid-2">
        {!master && <Field label="Employee"><Select name="employee" required value={person} onChange={e=>setPerson(e.target.value)}>
          <option value="">Select employee</option>{data.people?.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}
        </Select></Field>}
        {salary && <Field label="Salary source"><Select name="source" value={source} onChange={e=>setSource(e.target.value)}>
          <option value="manual">Manual</option><option value="ctc">Finalized offer</option><option value="template">Approved template</option>
        </Select></Field>}
        {source==="template" && <Field label="Template"><Select required name="id"><option value="">Select template</option>
          {data.templates?.filter(t=>t.category==="salary-structure-template").map(t=><option key={t.id} value={t.id}>{t.name}</option>)}
        </Select></Field>}
        {cash && <Field label="Payment type"><Select name="source" value={source} onChange={e=>setSource(e.target.value)}>
          <option value="manual">Leave encashment</option><option value="comp">Comp-off payment</option>
        </Select></Field>}
        {cash && source==="comp" && <Field label="Oldest unused comp-off"><Select key={person} required name="id">
          <option value="">Select approved credit</option>{data.comp?.filter(c=>c.employee_id===person).map(c=>
          <option key={c.id} value={c.id}>{displayDate(c.worked)} · {c.days} days</option>)}</Select></Field>}
        {cash && source!=="comp" && <Field label="Approved claim"><Select key={person} required name="id"><option value="">Select claim</option>
          {data.cash?.filter(c=>c.employee_id===person).map(c=><option key={c.id} value={c.id}>{c.days} days · INR {c.amount}</option>)}
        </Select></Field>}
        {rate && <Field label="Eligible employees (leave empty for all)">
          <Select name="employees" multiple>{data.people?.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</Select>
        </Field>}
        {!master && !salary && !!data.templates?.length && <Field label="Approved category">
          <Select name="id" required><option value="">Select category</option>{data.templates.map(t=>
            <option key={t.id} value={t.id}>{t.name}</option>)}</Select>
        </Field>}
        {!cash && !salary && !loan && (master || !data.templates?.length) && input("name", master ? "Name" : "Description")}
        {!cash && !salary && input("reference", master ? "Code" : "Unique reference", "text",
          ["payroll-policy","payroll-calendar","overtime-rate-master","bank-payment-configuration"].includes(menu) ? "DEFAULT" : undefined)}
        {(salary || master) && input("effective","Effective from","date",month+"-01")}
        {master && <Field label="Version status"><Select name="active"><option value="true">Active</option><option value="false">Inactive</option></Select></Field>}
        {policy && input("amount","Comp-off rate per day (0 disables payment)","number","0")}
        {menu==="payroll-calendar" && input("cutoff","Cutoff day","number","31")}
        {source==="manual" && !cash && !policy && !["payroll-calendar","bank-payment-configuration"].includes(menu)
          && input("amount",salary || template ? "Monthly basic" : loan ? "Principal" : menu==="overtime-rate-master" ? "Hourly rate" : rate || component ? "Amount or rate (%)" : master ? "Maximum amount (0 for none)" : "Amount","number")}
        {loan && input("installment","Monthly installment","number")}
        {(component || rate) && <>
          <Field label="Calculation"><Select name="basis"><option value="fixed">Fixed amount</option>
            <option value="basic">Percentage of basic</option>{rate && <option value="gross">Percentage of gross</option>}</Select></Field>
          <Field label="Treatment"><Select name="kind"><option value="deduction">Deduction</option>
            {component ? <option value="earning">Earning</option> : <option value="employer">Employer contribution</option>}</Select></Field>
        </>}
        {rate && <>
          {input("floor","Minimum gross","number","0")}
          {input("ceiling","Maximum gross (0 for none)","number","0")}
          {input("limit","Amount cap (0 for none)","number","0")}
        </>}
        {(salary || master) && input("reason",master ? "Source and applicability" : "Reason")}
      </div>
      {(salary || template) && source==="manual" && <>
        <Field label="Add approved component"><Select value="" onChange={e=>{
          const t = data.templates?.find(item=>item.id===e.target.value);
          if(t) setLines([...lines,{name:t.name,kind:t.kind,calc_type:t.basis==="basic"?"percent_of_basic":"fixed",value:t.amount}]);
        }}><option value="">Select component</option>{data.templates?.filter(t=>t.category==="salary-component-master").map(t=>
          <option key={t.id} value={t.id}>{t.name}</option>)}</Select></Field>
        {lines.map((line,i)=><div key={i} className="grid-2">
          <Field label="Component"><Input required maxLength={80} value={line.name} onChange={e=>update(i,{name:e.target.value})}/></Field>
          <Field label="Type"><Select value={line.kind} onChange={e=>update(i,{kind:e.target.value})}><option value="earning">Earning</option><option value="deduction">Deduction</option></Select></Field>
          <Field label="Basis"><Select value={line.calc_type} onChange={e=>update(i,{calc_type:e.target.value})}><option value="fixed">Fixed</option><option value="percent_of_basic">% of basic</option></Select></Field>
          <Field label="Value"><Input type="number" min="0" step="0.01" required value={line.value} onChange={e=>update(i,{value:e.target.value})}/></Field>
          <Button small onClick={()=>setLines(lines.filter((_,n)=>n!==i))}>Remove component</Button>
        </div>)}
        <Button onClick={()=>setLines([...lines,{name:"",kind:"earning",calc_type:"fixed",value:""}])}>Add component</Button>
      </>}
      <Button type="submit" variant="primary">Submit for approval</Button>
    </form>
  </Panel>;
}
