import { Field, Input, Select } from "@platform/ui";
import type { Choice, LeaveFlow, Workspace } from "../hooks/useLeave";

export function Pick({label,name,items,optional=false,value,change}:{
  label:string; name:string; items?:Choice[]; optional?:boolean; value?:string; change?:(v:string)=>void;
}) {
  return <Field label={label}><Select name={name} required={!optional} value={value}
    onChange={change ? e=>change(e.target.value) : undefined}>
    <option value="">{optional ? "All" : "Choose"}</option>
    {items?.map(item=><option key={item.id} value={item.id}>{item.code ? item.code+" · " : ""}{item.name}</option>)}
  </Select></Field>;
}

export function LeaveFilters({flow,data,details}: {flow:LeaveFlow;data:Workspace;details:boolean}) {
  const {filters:f,setFilters,isHr}=flow;
  function change(k:string,v:string){
    flow.action.reset();
    if(k==="company")setFilters({year:f.year,company:v});
    else if(k==="year")setFilters({...f,year:v,start:"",end:""});
    else if(k==="branch" || k==="department")setFilters({...f,employee:"",[k]:v});
    else setFilters({...f,[k]:v});
  }
  const select=(label:string,k:string,items?:Choice[])=><Pick label={label} name={k} items={items}
    optional value={f[k]??""} change={v=>change(k,v)}/>;
  return <div className="grid-form">
    <Field label="Opening year"><Select value={f.year} onChange={e=>change("year",e.target.value)}>
      {Array.from({length:101},(_,i)=><option key={i}>{2000+i}</option>)}
    </Select></Field>
    {isHr && select("Company","company",data.companies)}
    {details && <>
      {isHr && select("Branch","branch",data.branches)}
      {isHr && select("Department","department",data.departments)}
      {select("Employee","employee",data.people)}
      {select("Leave type","leave_type",data.types)}
      <Field label="Request status"><Select value={f.state??""} onChange={e=>change("state",e.target.value)}>
        <option value="">All</option>{["pending","approved","rejected","cancelled"].map(s=><option key={s}>{s}</option>)}
      </Select></Field>
      {["start","end"].map(k=><Field key={k} label={k==="start"?"Requests from":"Requests to"}>
        <Input type="date" value={f[k]??""} onChange={e=>change(k,e.target.value)}/>
      </Field>)}
    </>}
  </div>;
}
