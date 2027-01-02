import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { HR, qs } from "../api";
import { useAccess } from "../components/common";
import { leaveAction } from "../schemas/leave";

export type Row = Record<string, string | number | boolean | null>;
export type Choice = {id:string; name:string; company?:string; active?:boolean; code?:string; is_paid?:boolean};
export type Workspace = {
  me:string; today:string; range:string[]; companies:Choice[]; people:Choice[]; types:Choice[]; departments?:Choice[];
  branches?:Choice[]; grades?:Choice[]; periods?:Row[]; policies?:Row[];
  requests:Row[]; balances:Row[]; history:Row[]; ledger:Row[]; claims:Row[]; cash:Row[];
  impacts:Row[]; holidays:Row[]; days:Row[];
};
export type Filters = Record<string,string>;
export type Command = {op:string;payload:Record<string,unknown>;file?:File};
const endpoint = HR + "/leave-management/";

function download(blob:Blob,name:string) {
  const a=document.createElement("a");
  a.href=URL.createObjectURL(blob);
  a.download=name;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}

export function useLeave(page:string) {
  const {me,isHr,employee,can}=useAccess();
  const scope=[me?.user.id,me?.active_assignment_id];
  const client=useQueryClient();
  const [filters,setFilters]=useState<Filters>({year:String(new Date().getFullYear())});
  const mine=["Applications","Leave History"].includes(page) || (page==="Leave Cancellation" && !isHr);
  const params={...filters,mine};
  const query=useQuery({
    queryKey:["hrms","leave-workspace",...scope,params],
    queryFn:({signal})=>apiFetch<Workspace>(endpoint+qs(params),{signal}),
    retry:false,gcTime:0,
  });
  const action=useMutation({
    retry:false,gcTime:0,
    mutationFn:async ({op,payload,file}:Command):Promise<Record<string,unknown>>=>{
      const command=leaveAction.parse({op,payload});
      if(op==="export"){
        const ext=String(payload.export);
        download(await apiFetch<Blob>(endpoint+qs({...params,report:String(payload.report),export:ext}),{binary:true}),"leave."+ext);
        return {downloaded:true};
      }
      if(op==="evidence"){
        download(await apiFetch<Blob>(endpoint,{method:"POST",json:command,binary:true}),"evidence.pdf");
        return {downloaded:true};
      }
      if(op==="apply"){
        const body=new FormData();
        Object.entries(payload).forEach(([k,v])=>body.set(k,String(v)));
        if(file) body.set("upload",file);
        await apiFetch(HR+"/leave-requests/",{method:"POST",body});
        return {submitted:true};
      }
      if(["cancel","approve","reject"].includes(op)){
        await apiFetch(HR+"/leave-requests/"+payload.id+"/"+op+"/",{method:"POST",json:{note:payload.note||""}});
        return {saved:true};
      }
      if(file){
        const body=new FormData();
        body.set("op",op);
        body.set("payload",JSON.stringify(payload));
        body.set("upload",file);
        return apiFetch(endpoint,{method:"POST",body});
      }
      return apiFetch(endpoint,{method:"POST",json:command});
    },
    onSuccess:async (_,cmd)=>{
      if(["preview","export","evidence"].includes(cmd.op))return;
      await client.invalidateQueries({queryKey:["hrms"]});
    },
  });
  return {query,action,filters,setFilters,isHr,employee,can};
}
export type LeaveFlow=ReturnType<typeof useLeave>;
