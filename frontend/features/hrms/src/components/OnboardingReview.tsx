import { DateControl, localDay, displayTimestamp } from "@platform/ui";
import {useState} from "react";
import {useQuery} from "@tanstack/react-query";
import {apiFetch} from "@platform/api-client";
import {HR} from "../api";
import {useJoining,type Details,type Run} from "../hooks/useOnboardingDocuments";
import {Feedback,Summary} from "../pages/OnboardingDocuments";
import {AppointmentDetails} from "./AppointmentDetails";
import {DocumentChecklist} from "./DocumentChecklist";

export const joiningMenus=["joining-forms","document-verification","joining-confirmation","appointment-letters","employee-activation"];
type Row=Pick<Details,"name"|"code"|"stage"|"expected"> & {id:string;company:string};

function Decisions({d,run}:{d:Details;run:Run}){
 return <>
 <form onSubmit={e=>{
 e.preventDefault();const data=new FormData(e.currentTarget);
 run("return",{reason:data.get("reason"),sections:data.getAll("section")});
 }}>
 <fieldset><legend>Request corrections</legend>
 {[...Object.keys(d.summary.states),"documents",...Object.keys(d.forms).filter(k=>d.forms[k]?.required==="yes")].map(key=>
 <label key={key}><input type="checkbox" name="section" value={key}/> {key}</label>)}
 <label>Correction instructions<textarea name="reason" required maxLength={500}/></label>
 <button>Return selected sections</button></fieldset></form>
 <form onSubmit={e=>{
 e.preventDefault();if(window.confirm("Approve the complete submission?"))run("verify",{data:{background:true,references:true,photos:true,declaration:true}});
 }}><fieldset><legend>Final checks</legend>
 {["Background cleared","References cleared","Four photographs received","Declaration, bank, KYC, signature and applicable forms checked"].map(label=>
 <label key={label}><input type="checkbox" required/> {label}</label>)}
 <button>Verify and approve</button></fieldset></form></>;
}

function Case({menu,id}:{menu:string;id:string}){
 const flow=useJoining("",menu,id);
 const {query:q,mutation:m,run}=flow;
 const d=q.data;
 return <><Feedback flow={flow}/>{d && !q.error && <fieldset key={d.revision} disabled={m.isPending}>
 <legend>{d.name} · {d.code} · {d.stage}</legend>
 <p>Expected joining {d.expected} · Joined {d.joined??"Pending"}</p>
 {menu==="joining-forms" && <>
 <Summary d={d} run={run}/>
 <form onSubmit={e=>{
 e.preventDefault();run("configure",{data:Object.fromEntries(new FormData(e.currentTarget))});
 }}><fieldset disabled={!d.can_act||d.stage!=="editing"}><legend>Statutory applicability</legend>
 {["epf","esic"].map(k=><div key={k}><label>{k.toUpperCase()}
 <select required name={k} defaultValue={d.config[k]??""}><option value="">Choose applicability</option><option value="yes">Required</option><option value="no">Not applicable</option></select></label>
 <label>Employer code if applicable<input name={k+"_code"} defaultValue={d.config[k+"_code"]}/></label></div>)}
 <button>Save applicability</button></fieldset></form></>}
 {menu==="document-verification" && (["editing","returned"].includes(d.stage)?<p>Awaiting employee submission.</p>:<>
 <Summary d={d} run={run}/><DocumentChecklist d={d} run={run}/>
 {d.can_act && d.stage==="submitted" && <Decisions d={d} run={run}/>}</>)}
 {menu==="joining-confirmation" && (d.stage==="approved" && d.can_act?<form onSubmit={e=>{
 e.preventDefault();run("join",{confirmed:true,data:Object.fromEntries(new FormData(e.currentTarget))});
 }}>
 {Object.entries(d.choices).map(([key,options])=><label key={key}>{key}
 <select required name={key} defaultValue={d.assignment[key]}><option value="">Select</option>
 {options.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}</select></label>)}
 <label>Actual joining date<DateControl type="date" required name="date" max={localDay()}/></label>
 <label>Work email<input type="email" name="work_email" required defaultValue={d.work_email}/></label>
 <label><input required type="checkbox"/> Employee has joined</label><button>Confirm joining</button></form>:<p>Joining requires an approved profile and confirmation rights.</p>)}
 {menu==="appointment-letters" && <AppointmentDetails d={d} run={run} hr/>}
 {menu==="employee-activation" && <>
 <AppointmentDetails d={d} run={run} activation/>
 {d.can_act && d.stage==="signed" && <form onSubmit={e=>{
 e.preventDefault();if(window.confirm("Activate employee and end restricted access?"))run("activate",{username:new FormData(e.currentTarget).get("username"),confirmed:true});
 }}><label>Employee username<input name="username" defaultValue={d.code} required/></label>
 <label><input required type="checkbox"/> Signed appointment checked</label><button>Activate employee</button></form>}</>}
 <details><summary>Case history</summary>{d.history?.map((v,i)=><p key={i}>{v.event} · {displayTimestamp(v.created_at)}</p>)}</details>
 </fieldset>}</>;
}

export function OnboardingReview({menu}:{menu:string}){
 const [id,select]=useState("");
 const [term,search]=useState("");
 const path=HR+"/joining/"+menu+"/";
 const q=useQuery({queryKey:["hr-joining",path],queryFn:({signal})=>apiFetch<Row[]>(path,{signal,cache:"no-store"}),enabled:!id,gcTime:0,retry:false});
 const rows=q.data?.filter(row=>[row.name,row.code,row.company,row.stage].join(" ").toLowerCase().includes(term.toLowerCase()));
 return <section className="joining-review">
 <style>{".joining-review fieldset{border:1px solid #D9D9EA;border-radius:10px;padding:1rem;margin:1rem 0;min-width:0}.joining-review summary{cursor:pointer;color:#010073;padding:.65rem}.joining-review label{display:block;margin:.75rem 0}.joining-review input[type=checkbox],.ob-portal input[type=checkbox]{width:auto}.joining-review button{margin:.35rem}.joining-review p{overflow-wrap:anywhere}"}</style>
 <h1 style={{textTransform:"capitalize"}}>{menu.replaceAll("-"," ")}</h1>
 {id?<><button onClick={()=>select("")}>All cases</button><Case menu={menu} id={id}/></>:<>
 <label>Search name, code, company or stage<input value={term} onChange={e=>search(e.target.value)}/></label>
 <button onClick={()=>void q.refetch()}>Refresh</button>
 {q.error?<p role="alert">{q.error.message}</p>:q.isLoading?<p>Loading cases…</p>:!rows?.length?<p>No matching cases.</p>:
 rows.map(r=><article key={r.id}><button onClick={()=>select(r.id)}>{r.name} · {r.code}</button> {r.company} · {r.stage} · {r.expected}</article>)}</>}
 </section>;
}
