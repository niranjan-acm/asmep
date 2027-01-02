import { displayDate, displayTimestamp } from "@platform/ui";
import { Button, Field, Input, Notice, PageHeader, Panel, Select, Textarea } from "@platform/ui";
import { useState, type FormEvent } from "react";
import { ErrorNote } from "./common";
import { LeaveFilters, Pick } from "./LeaveFilters";
import { LeaveSummary } from "./LeaveSummary";
import { LeaveTable } from "./LeaveTable";
import { useLeave, type LeaveFlow, type Row, type Workspace } from "../hooks/useLeave";
import { leaveApplication, policyFields } from "../schemas/leave";
import { todayIso } from "../format";

const requestFields=["name","type","start","end","part","days","status","stage","returned","reason","note"];
const balanceFields=["name","type","year","allocated","carry","used","pending","available"];
const reportNames: Record<string,string>={
  requests:"Leave register",monthly:"Monthly totals",annual:"Annual totals",department:"Department totals",
  balances:"Balance report",ledger:"Transaction ledger",pending:"Pending requests",lop:"Leave without pay",
  claims:"Compensatory off",cash:"Encashments",carry:"Carry forward",expiry:"Expiry and lapse",impacts:"Attendance reconciliation",
};

function Calendar({data}:{data:Workspace}){
  const [month,setMonth]=useState(todayIso().slice(5,7));
  const year=Number(data.range[0].slice(0,4));
  const start=new Date(year,Number(month)-1,1);
  const length=new Date(year,Number(month),0).getDate();
  return <Panel title="Leave calendar">
    <Field label="Month"><Select value={month} onChange={e=>setMonth(e.target.value)}>
      {Array.from({length:12},(_,i)=><option key={i} value={String(i+1).padStart(2,"0")}>
        {new Date(year,i,1).toLocaleString("en",{month:"long"})}</option>)}
    </Select></Field>
    <div style={{overflowX:"auto"}}><div style={{display:"grid",gridTemplateColumns:"repeat(7,minmax(115px,1fr))",gap:6}}>
      {["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].map(d=><b key={d}>{d}</b>)}
      {Array.from({length},(_,i)=>{
        const date=year+"-"+month+"-"+String(i+1).padStart(2,"0");
        const records=data.requests.filter(r=>{
          if(!["pending","approved"].includes(String(r.status)))return false;
          const charged=data.days.filter(item=>item.request_id===r.id);
          return charged.length ? charged.some(item=>item.date===date) : String(r.start)<=date && String(r.end)>=date;
        });
        return <div key={date} style={{gridColumn:i===0?start.getDay()+1:undefined,
          padding:10,minHeight:92,background:"#F5F6F8",color:"#383838"}}>
          <b>{i+1}</b>{data.holidays.filter(h=>h.date===date).map((h,j)=><div key={j}>{h.name}</div>)}
          {records.map(r=><div key={String(r.id)}>{r.name} · {r.code} · {r.part} · {r.status}</div>)}
        </div>;
      })}
    </div></div>
  </Panel>;
}

type Props={page:string;flow:LeaveFlow;data:Workspace};
function Operations({page,flow,data}:Props) {
  const [error,setError]=useState("");
  const [preview,setPreview]=useState("");
  const {action,filters,isHr}=flow;
  const company=filters.company;
  const types=<Pick label="Leave type" name="leave_type" items={data.types}/>;
  const people=data.people.filter(p=>p.active && p.company===company);
  const field=(name:string,label:string,type="text",value?:string,required=true)=>
    <Field label={label} key={name}><Input name={name} type={type} required={required}
      defaultValue={value} step={type==="number"?"any":undefined}/></Field>;
  const date=field("day","Effective date","date",data.today);
  const reason=<Field label="Reason"><Textarea name="reason" required maxLength={500}/></Field>;
  const reference=field("reference","Unique reference");
  const days=field("days","Days","number");
  const upload=(accept:string,required=true)=><Field label="Supporting file">
    <Input name="file" type="file" accept={accept} required={required}/></Field>;
  const submit=(op:string,title:string)=><Button type="submit" name="op" value={op}>{title}</Button>;
  function handle(e:FormEvent<HTMLFormElement>){
    e.preventDefault();
    setError("");
    const button=(e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement|null;
    let op=button?.value;
    if(!op)return;
    const form=new FormData(e.currentTarget);
    const file=form.get("file");
    form.delete("file");
    const payload:Record<string,unknown>=Object.fromEntries(form);
    for(const key of ["employee","department","branch","grade"])if(payload[key]==="")payload[key]=null;
    if(["policy","period","allocate","import","expire"].includes(op))payload.company=company;
    if(op==="policy"){
      payload.stages=String(payload.stages).split(",");
      for(const k of ["half_day","prorate","sandwich","count_off","probation","half_comp"])payload[k]=form.has(k);
      payload.confirmed=true;
      const result=policyFields.safeParse(payload);
      if(!result.success)return setError(result.error.issues[0].message);
    }
    if(["preview","apply"].includes(op)){
      const result=leaveApplication.safeParse(payload);
      if(!result.success)return setError(result.error.issues[0].message);
      if(op==="apply" && action.data?.document && (!(file instanceof File)||!file.size))
        return setError("Attach the required PDF.");
    }
    const key=JSON.stringify(payload);
    const checking=op==="preview" || op==="cash_preview" || op==="close_preview";
    if(["apply","cash","close"].includes(op) && preview!==key)return setError("Preview the current values first.");
    if(op.startsWith("cash")||op.startsWith("close")){
      payload.confirmed=!checking;
      op=op.split("_")[0];
    }
    if(!checking && !window.confirm("Confirm "+button?.textContent+"?"))return;
    const current=e.currentTarget;
    action.mutate({op,payload,file:file instanceof File && file.size && ["apply","import"].includes(op)?file:undefined},
      {onSuccess:()=>{setPreview(checking?key:"");if(!checking)current.reset();}});
  }
  if(["Leave Policy","Leave Allocation","Leave Adjustment","EL Deductions","Leave Year Closing"].includes(page)
    && !company)return <Notice tone="warn">Choose a company to manage its leave records.</Notice>;
  const form=(title:string,children:React.ReactNode)=><Panel title={title}>
    <form className="stack" onSubmit={handle} onChange={()=>{setPreview("");setError("");action.reset();}}>
      <div className="grid-form">{children}</div>
      {error && <p role="alert">{error}</p>}
    </form>
  </Panel>;
  const buttons=(children:React.ReactNode)=><div className="row">{children}</div>;
  if(page==="Applications")return <>
    <LeaveTable title="Your balances" rows={data.balances} fields={balanceFields}/>
    {form("Request leave",<>
      {types}{field("start_date","From","date",data.today)}{field("end_date","To","date",data.today)}
      <Field label="Day part"><Select name="part"><option value="full">Full day</option>
        <option value="am">First half</option><option value="pm">Second half</option></Select></Field>
      {reason}{field("contact","Alternative contact","text","",false)}
      {field("handover","Work handover","text","",false)}{upload(".pdf",false)}
      {buttons(<>{submit("preview","Preview days")}{preview && submit("apply","Submit leave")}</>)}
    </>)}
  </>;
  if(page==="Leave Policy")return <>
    {form("Open a leave period",<>{field("start","Start date","date")}{field("end","End date","date")}
      {submit("period","Create period")}</>)}
    <LeaveTable title="Leave periods" rows={data.periods??[]} fields={["start","end","closed"]}/>
    {form("Activate a dated policy",<>
      {field("name","Policy name")}{types}{field("effective","Effective from","date")}
      <Pick label="Branch" name="branch" items={data.branches} optional/>
      <Pick label="Grade" name="grade" items={data.grades} optional/>
      <Pick label="Department" name="department" items={data.departments} optional/>
      <Field label="Employment"><Select name="employment"><option value="">All</option>
        {["full_time","part_time","contract","intern"].map(k=><option key={k}>{k}</option>)}</Select></Field>
      <Field label="Allocation"><Select name="frequency"><option>annual</option><option>monthly</option><option>manual</option></Select></Field>
      <Field label="Approval chain"><Select name="stages">
        {["approver","manager","hr","manager,hr","manager,head","manager,head,hr","head,hr"].map(k=>
          <option key={k} value={k}>{k.replaceAll(","," → ")}</option>)}</Select></Field>
      {Object.entries({quota:"Annual entitlement",minimum:"Minimum days",maximum:"Maximum days",
        notice:"Advance notice (days)",backdate:"Backdate limit (days)",negative:"Negative limit",document_after:"PDF required from day",
        carry:"Carry limit",cash_limit:"Encashment limit",retain:"Retained days",rate:"Amount per day",
        comp_minutes:"Comp-off minimum minutes",expiry:"Comp-off expiry (days)"}).filter(([,label])=>label).map(([k,l])=>
        field(k,l,"number",["quota","minimum","maximum"].includes(k)?undefined:"0"))}
      {Object.entries({prorate:"Pro-rate joining",half_day:"Allow half day",probation:"Eligible during probation",
        sandwich:"Count intervening off days",count_off:"Count all calendar days",half_comp:"Half-day comp credit"}).map(([k,l])=>
          <label key={k}><input type="checkbox" name={k}/> {l}</label>)}
      {submit("policy","Activate policy")}
    </>)}
    <LeaveTable title="Policy versions" rows={data.policies??[]} fields={["name","type","version","effective","frequency","quota","stages","rules"]}/>
  </>;
  if(page==="Leave Allocation")return <>
    {form("Process allocation or monthly credit",<>{types}{date}
      <Pick name="department" label="Department" items={data.departments} optional/>
      <Pick name="employee" label="Employee" items={people} optional/>{submit("allocate","Process allocation")}</>)}
    <p>XLSX columns in order · employee_code, leave_code, days, reference, reason. Credits are additive.</p>
    {form("Import credits",<>{date}{upload(".xlsx")}{submit("import","Import credits")}</>)}
  </>;
  if(page==="EL Deductions"||page==="Leave Adjustment")return form("Balance adjustment",<>
    <Pick name="employee" label="Employee" items={people}/>{types}{date}{days}{reference}{reason}
    {submit(page==="EL Deductions"?"el":"adjust",page==="EL Deductions"?"Post negative EL days":"Post adjustment")}</>);
  if(page==="Compensatory Off")return <>
    {data.me && form("Claim a worked holiday or weekly off",<>{types}{field("day","Worked date","date")}{reason}
      {submit("claim","Submit claim")}</>)}
    {isHr && company && form("Expired credits",submit("expire","Process expiry"))}
  </>;
  if(page==="Leave Encashment" && data.me)return form("Request encashment",<>{types}{days}{reason}
    {buttons(<>{submit("cash_preview","Preview amount")}{preview && submit("cash","Request encashment")}</>)}</>);
  if(page==="Leave Year Closing")return form("Review carry and lapse",<>
    <Pick name="period" label="Period" items={data.periods?.filter(p=>!p.closed).map(p=>({id:String(p.id),name:displayDate(String(p.start))+" to "+displayDate(String(p.end))}))}/>
    {buttons(<>{submit("close_preview","Preview closing")}{preview && submit("close","Close period")}</>)}</>);
  return null;
}

function Decisions({page,flow,data}:Props){
  const {action,isHr,can}=flow;
  function perform(op:string,r:Row,approve?:boolean){
    const note=["return","reject","resubmit"].includes(op)||approve===false ?
      window.prompt(op==="resubmit"?"Corrected reason":"Reason for this decision") : "";
    if(note===null || ((["return","reject","resubmit"].includes(op)||approve===false) && !note.trim()))return;
    if(op!=="evidence" && !window.confirm("Confirm this action?"))return;
    action.mutate({op,payload:{id:r.id,note,approve}});
  }
  const benefit=(r:Row,op:string)=>r.employee!==data.me && (isHr || can("leave.approve"))
    && (r.status==="pending" || (r.status==="reviewed" && isHr)) && <div className="row">
      <Button small onClick={()=>perform(op,r,true)}>{isHr?"Approve":"Recommend"}</Button>
      <Button small onClick={()=>perform(op,r,false)}>Reject</Button>
    </div>;
  if(page==="Compensatory Off")return <LeaveTable title="Comp-off claims" rows={data.claims}
    fields={["name","worked","days","expiry","status","reason","note"]} actions={r=>benefit(r,"review_claim")}/>;
  if(page==="Leave Encashment")return <LeaveTable title="Encashment requests" rows={data.cash}
    fields={["name","days","rate","amount","status","reason","note"]} actions={r=>benefit(r,"review_cash")}/>;
  const rows=data.requests.filter(r=>{
    if(page==="Approvals")return r.status==="pending" && !r.returned;
    if(page==="Leave Cancellation")return ["pending","approved"].includes(String(r.status));
    if(page==="LOP")return !r.paid && r.status==="approved";
    return true;
  });
  return <LeaveTable title={page==="Approvals"?"Waiting for a decision":"Leave requests"} rows={rows}
    fields={requestFields} actions={r=><div className="stack">
      {r.evidence && <Button small onClick={()=>perform("evidence",r)}>Evidence</Button>}
      {page==="Approvals" && data.me!==r.employee && <>
        <Button small onClick={()=>perform("approve",r)}>Approve</Button>
        <Button small onClick={()=>perform("return",r)}>Return</Button>
        <Button small onClick={()=>perform("reject",r)}>Reject</Button>
      </>}
      {page==="Leave Cancellation" && <Button small onClick={()=>perform("cancel",r)}>
        {r.status==="pending"?"Withdraw":"Cancel"}</Button>}
      {r.returned && r.employee===data.me && <Button small onClick={()=>perform("resubmit",r)}>Correct and resubmit</Button>}
      <details><summary>History</summary>
        {data.history.filter(h=>h.request_id===r.id).map((h,i)=><p key={i}>{displayTimestamp(String(h.created_at))} · {h.stage} · {h.action} {h.note}</p>)}
        {r.handover && <p>Handover · {r.handover}</p>}
      </details>
    </div>}/>;
}

function Feedback({result}:{result: Record<string,unknown>}) {
  const labels:Record<string,string>={saved:"Saved",submitted:"Submitted",document:"PDF required",stages:"Approval stages",
    dates:"Dates",days:"Days",processed:"Processed",amount:"Amount",rate:"Rate",accounts:"Accounts",
    carry:"Carry forward",lapse:"Lapse",downloaded:"Downloaded"};
  return <Notice tone="ok">{Object.entries(result).map(([key,v])=>
    <span key={key}>{labels[key]??key} · {Array.isArray(v)?v.join(", "):typeof v==="boolean"?(v?"Yes":"No"):String(v)}　</span>)}</Notice>;
}

export function LeaveWorkflow({page}:{page:string}) {
  const flow=useLeave(page);
  const {query,action,filters}=flow;
  const data=query.data;
  const [report,setReport]=useState("requests");
  const details=["Leave Dashboard","Leave Reports","Team Leave","Leave Ledger","Leave History","Approvals","LOP","Leave Balance"].includes(page);
  const title=page==="Applications"?"Leave Application":page==="Approvals"?"Leave Approvals":page;
  return <div className="stack">
    <PageHeader title={title} subtitle="Leave Management"/>
    <ErrorNote error={query.error ?? action.error}/>
    {query.isError && <Button onClick={()=>flow.setFilters({year:String(new Date().getFullYear())})}>Reset filters</Button>}
    {query.isLoading && <p>Loading leave records…</p>}
    {data && <fieldset className="stack" style={{border:0,padding:0,minWidth:0}} disabled={action.isPending}>
      <LeaveFilters flow={flow} data={data} details={details}/>
      {action.isPending && <p role="status">Processing request…</p>}
      {action.data && <Feedback result={action.data}/>}
      {!data.me && (["Applications","Leave History"].includes(page) || (page==="Leave Cancellation" && !flow.isHr)) ?
        <Notice tone="warn">A linked employee profile is required for personal leave.</Notice> :
        <Operations key={page+JSON.stringify(filters)} page={page} flow={flow} data={data}/>}
      {page==="Leave Dashboard" && <LeaveSummary data={data}/>}
      {page==="Leave Calendar" && <Calendar data={data}/>}
      {page==="Leave Reports" && <Panel title="Download report">
        <div className="row"><Select aria-label="Report" value={report} onChange={e=>setReport(e.target.value)}>
          {Object.entries(reportNames).map(([v,l])=><option key={v} value={v}>{l}</option>)}
        </Select>
        {["xlsx","pdf"].map(ext=><Button key={ext} onClick={()=>action.mutate({op:"export",payload:{report,export:ext}})}>
          {ext.toUpperCase()}</Button>)}</div>
        <p>Request dates apply to leave and attendance. Balances and benefits use the opening year.</p>
      </Panel>}
      {["Leave Dashboard","Leave History","Leave Cancellation","Team Leave","Approvals","LOP","Compensatory Off","Leave Encashment"].includes(page)
        && <Decisions page={page} data={data} flow={flow}/>}
      {["Leave Balance","Leave Allocation","Leave Adjustment"].includes(page) &&
        <LeaveTable title="Balances" rows={data.balances} fields={balanceFields}/>}
      {["Leave Ledger","EL Deductions"].includes(page) &&
        <LeaveTable title="Posted transactions" rows={data.ledger.filter(r=>page==="Leave Ledger"||r.kind==="el")}
          fields={["date","name","type","kind","posted","reserved","available","remarks","reference"]}/>}
    </fieldset>}
  </div>;
}
