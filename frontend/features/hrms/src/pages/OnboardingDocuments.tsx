import { DateControl, localDay, displayDate } from "@platform/ui";
import {useEffect,useState} from "react";
import { useQueryClient } from "@tanstack/react-query";
import { ApiError } from "@platform/api-client";
import {useJoining,type Details,type Run,type Joining,type StatForm} from "../hooks/useOnboardingDocuments";
import {AppointmentDetails} from "../components/AppointmentDetails";
import {DocumentChecklist} from "../components/DocumentChecklist";

export function Feedback({flow}:{flow:Joining}){
 const {mutation:m,query:q}=flow;
 const error=q.error??m.error;
 return <>{error && <p role="alert">{error.message}</p>}
 {m.isPending && <p role="status">Processing…</p>}
 {m.isSuccess && <p role="status">Done.</p>}
 {m.data?.setup && <aside>One-time login setup for {m.data.username}. Share securely before leaving this page.
 <p style={{overflowWrap:"anywhere"}}>{m.data.setup}</p><button onClick={()=>m.reset()}>Dismiss</button></aside>}
 <button disabled={m.isPending} onClick={()=>void q.refetch()}>Refresh</button></>;
}
export function Summary({d,run}:{d:Details;run:Run}){
 return <>
 <p>Profile sections complete {d.summary.completed} / {d.summary.total}</p>
 {Object.entries(d.summary.states).map(([name,s])=><details key={name}>
 <summary>{name} · {s.status}</summary>
 {[name,...(name==="personal"?["details"]:name==="skills"?["languages"]:[])].map(group=>d.profile?.[group]?.map((row,i)=>
 <p key={group+i}>{Object.entries(row).filter(([,v])=>v).map(([k,v])=>k.replaceAll("_"," ")+" · "+v).join(" | ")}</p>))}
 </details>)}
 {Object.entries(d.forms).map(([key,f])=><section key={key}><h4>{key.toUpperCase()} · {f.required==="no"?"Not applicable":f.required!=="yes"?"Awaiting HR":f.completed?"Completed":"Pending"}</h4>
 {d.can_act && f.required==="yes" && f.completed && (key==="epf"?["epf_form_11","epf_form_2"]:["esic_form"]).map(kind=>
 <button key={kind} onClick={()=>run("print",{kind},"pdf")}>Download {kind.replaceAll("_"," ").toUpperCase()} review PDF</button>)}</section>)}
 {d.proof && <p>Last declaration · {d.proof.place} · {displayDate(String(d.proof.date ?? ""))} · {d.proof.text}</p>}
 </>;
}
function Statutory({kind,f,run,locked}:{kind:string;f:StatForm;run:Run;locked:boolean}){
 const [rows,setRows]=useState((f.data.rows??[]).map((v,id)=>({id,v})));
 if(f.required!=="yes")return <p>{f.required==="no"?"HR marked this form as not applicable.":"Waiting for HR to confirm applicability."}</p>;
 function input(k:string,value:unknown,prefix=""){
 const name=prefix+k;
 const initial=typeof value==="string"?value:"";
 return <label key={name}>{k.replaceAll("_"," ")}
 {["previous_epf","previous_eps","international_worker","lives_with_employee"].includes(k)?
 <select name={name} defaultValue={initial}><option value="">Select</option><option value="yes">Yes</option><option value="no">No</option></select>:
 <DateControl max={k.endsWith("_date") || k === "passport_from" ? localDay() : undefined} name={name} maxLength={300} defaultValue={initial} type={k.endsWith("_date")||["passport_from","passport_until"].includes(k)?"date":"text"}/>}</label>;
 }
 return <form onSubmit={e=>{
 e.preventDefault();const data=new FormData(e.currentTarget);
 const read=(keys:string[],prefix="")=>Object.fromEntries(keys.map(k=>[k,data.get(prefix+k)]));
 run("form",{kind,confirmed:(e.nativeEvent as SubmitEvent).submitter?.getAttribute("value")==="complete",
 data:{...read(f.fields),rows:rows.map(r=>read(f.columns,r.id+"-"))}});
 }}>
 <p>{kind==="epf"?"Form 11 and Form 2 · Previous membership, nominations and EPS family":"Insurance and family information"} · Version {f.version}</p>
 <p>Personal and address details come from your profile. Fill previous employment and international details where applicable.</p>
 <fieldset disabled={locked}><div className="ob-fields">{f.fields.map(k=>input(k,f.data[k]))}</div>
 <h3>{kind==="epf"?"EPF nominees · 100% total":"Family members"}</h3>
 {rows.map(r=><fieldset key={r.id}>{f.columns.map(k=>input(k,r.v[k],r.id+"-"))}
 <button type="button" onClick={()=>setRows(rows.filter(row=>row.id!==r.id))}>Remove row</button></fieldset>)}
 <button type="button" onClick={()=>setRows([...rows,{id:Date.now(),v:{}}])}>Add row</button>
 <button value="draft">Save draft</button><button value="complete">Mark complete</button>
 </fieldset></form>;
}
export function OnboardingDocuments({page,token,exit,dirty}:{page:string;token:string;exit:(note:string)=>void;dirty:(v:boolean)=>void}){
 const client=useQueryClient();
 const flow=useJoining(token,"portal","");
 const {query:q,mutation:m,run}=flow;
 const d=q.data;
 const error=q.error??m.error;
 useEffect(()=>{if(error instanceof ApiError && [401,403].includes(error.status))exit("Sign in again.")},[error,exit]);
 useEffect(()=>{
   if(m.isSuccess && !m.variables.extension){
     dirty(false);
     void client.invalidateQueries({queryKey:["restricted-onboarding","progress"]});
   }
 },[m.isSuccess,m.variables,dirty,client]);
 const kind=page==="EPF Form"?"epf":"esic";
 return <section onChange={()=>dirty(true)}><h2>{page}</h2><Feedback flow={flow}/>
 {d && !q.error && <fieldset disabled={m.isPending} key={d.revision}><legend>{d.stage}</legend>
 {Object.entries(d.corrections).map(([key,note])=><p role="alert" key={key}>{key} · {note}</p>)}
 {page==="Documents Upload"?<DocumentChecklist d={d} run={run}/>:page==="Appointment letter"?<AppointmentDetails d={d} run={run}/>:
 page==="Declaration & Submission"?<>
 <Summary d={d} run={run}/>
 {d.documents.map(item=><p key={item.key}>{item.label} · {item.status}</p>)}
 {["editing","returned"].includes(d.stage) && <form onSubmit={e=>{
 e.preventDefault();run("submit",{place:new FormData(e.currentTarget).get("place"),confirmed:true});
 }}><label>Place<input required name="place" maxLength={100}/></label>
 <label><input required type="checkbox"/> {d.declaration}</label><button>Submit and lock for HR review</button></form>}</>:
 <Statutory kind={kind} f={d.forms[kind]!} run={run} locked={d.stage!=="editing" && !d.corrections[kind]}/>}
 </fieldset>}</section>;
}
