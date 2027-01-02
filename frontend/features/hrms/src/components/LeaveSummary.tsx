import type { Workspace } from "../hooks/useLeave";

export function LeaveSummary({data}: {data:Workspace}) {
  const approved=data.requests.filter(r=>r.status==="approved");
  const pending=(s:unknown)=>s==="pending" || s==="reviewed";
  const cards=[
    ["Active employees",data.people.filter(p=>p.active).length],
    ["On leave today",new Set(approved.filter(r=>String(r.start)<=data.today && String(r.end)>=data.today).map(r=>r.employee)).size],
    ["Awaiting decisions",data.requests.filter(r=>r.status==="pending" && !r.returned).length],
    ["Upcoming requests",approved.filter(r=>String(r.start)>data.today).length],
    ["Unpaid days",approved.filter(r=>!r.paid).reduce((n,r)=>n+Number(r.days),0)],
    ["Comp-off pending",data.claims.filter(r=>pending(r.status)).length],
    ["Encashments pending",data.cash.filter(r=>pending(r.status)).length],
    ["Credits with expiry",data.claims.filter(r=>r.status==="approved" && r.expiry).length],
  ] as const;
  return <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(180px,1fr))",gap:12}}>
    {cards.map(([title,count])=><div key={title} style={{background:"#010073",color:"#FFFFFF",padding:18}}>
      <div>{title}</div><strong style={{fontSize:28}}>{count}</strong>
    </div>)}
  </div>;
}
