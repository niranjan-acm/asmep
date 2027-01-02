import type { Details,Run } from "../hooks/useOnboardingDocuments";

export function AppointmentDetails({d,run,hr=false,activation=false}:{d:Details;run:Run;hr?:boolean;activation?:boolean}){
 const letter=d.letter;
 return <section><h3>Appointment letter</h3>
 {!letter && <p>Available after HR confirms joining and issues the letter.</p>}
 {letter && <>
 <p>{letter.reference} · {letter.status}</p>
 {!activation && <button onClick={()=>run("letter",{kind:"pdf"},"pdf")}>Download PDF for review</button>}
 {hr && <button onClick={()=>run("letter",{kind:"word"},"docx")}>Download Word</button>}
 {letter.status==="signed" && <button onClick={()=>run("letter",{kind:"signed"},"pdf")}>Signed PDF</button>}
 {d.can_act && letter.status==="issued" && !activation && <form onSubmit={e=>{
 e.preventDefault();const file=new FormData(e.currentTarget).get("file");
 if(window.confirm("Submit the employee-signed appointment letter?"))run("sign",{file});
 }}><label>Employee-signed letter, PDF up to 5 MiB<input type="file" required name="file" accept=".pdf"/></label><button>Submit signed PDF</button></form>}
 {hr && d.can_act && letter.status==="draft" && <button disabled={!letter.previewed}
 onClick={()=>{if(window.confirm("Issue this reviewed letter to the employee?"))run("issue")}}>Issue reviewed letter</button>}
 </>}
 {hr && d.can_act && ["joined","draft"].includes(d.stage) && <button onClick={()=>run("generate")}>{letter?"Create revised draft":"Generate appointment draft"}</button>}
 {hr && !!d.revisions?.length && <details><summary>Revision history</summary>
 {d.revisions.map(item=><p key={item.reference}>V{item.revision} · {item.status} · {item.reference}</p>)}
 </details>}
 </section>;
}
