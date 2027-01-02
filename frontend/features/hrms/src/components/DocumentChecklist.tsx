import type { Details,Run } from "../hooks/useOnboardingDocuments";

export function DocumentChecklist({d,run,hr=false}:{d:Details;run:Run;hr?:boolean}){
 return <section><h3>Joining documents</h3>
 {!hr && <p>PDF or JPG/PNG up to 5 MiB. Photo and signature up to 2 MiB. Resume in PDF or DOCX.</p>}
 {d.documents.map(item=>{
 const current=item.versions[0];
 return <details key={item.key} open={["missing","rejected"].includes(item.status)}>
 <summary>{item.label} · {item.status}</summary>
 {item.versions.map(v=><p key={v.id}><button onClick={()=>run("document",{id:v.id},v.extension)}>Download {v.code} v{v.version}</button> {v.status} {v.reason} {v.original_seen && " · Original seen"}</p>)}
 {!hr && ["editing","returned"].includes(d.stage) && item.status!=="verified" && <form onSubmit={e=>{
 e.preventDefault();const form=new FormData(e.currentTarget);run("attach",{slot:item.key,code:form.get("code"),file:form.get("file")});
 }}>
 <label>Type<select name="code">{item.codes.map(c=><option key={c}>{c}</option>)}</select></label>
 <input aria-label={item.label} type="file" name="file" required accept={item.key==="resume"?".pdf,.docx":["signature","photo"].includes(item.key)?".jpg,.jpeg,.png":".pdf,.jpg,.jpeg,.png"}/>
 <button>{current?"Replace":"Upload"}</button>
 {item.key==="resume" && <button type="button" onClick={()=>run("attach",{slot:item.key,source:"candidate",code:"RESUME"})}>Use application resume</button>}
 {item.key==="address" && <button type="button" onClick={e=>run("attach",{slot:item.key,source:"age",code:new FormData(e.currentTarget.form!).get("code")})}>Reuse matching age proof</button>}
 </form>}
 {hr && current && d.can_act && item.status==="pending" && d.stage==="submitted" && <form onSubmit={e=>{
 e.preventDefault();const form=new FormData(e.currentTarget);
 run("review",{id:current.id,reason:form.get("reason"),original:form.has("original"),confirmed:(e.nativeEvent as SubmitEvent).submitter?.getAttribute("value")==="approve"});
 }}>
 {item.original && <label><input type="checkbox" name="original"/> Original seen</label>}
 <label>Reason if rejected<input name="reason" maxLength={500}/></label>
 <button value="approve">Verify</button><button value="reject">Reject</button></form>}
 </details>;
 })}
 </section>;
}
