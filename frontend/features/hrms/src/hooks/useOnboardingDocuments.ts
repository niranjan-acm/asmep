import { apiFetch } from "@platform/api-client";
import { useQuery, useMutation } from "@tanstack/react-query";
import { access, base } from "./useOnboarding";
import { HR } from "../api";

type Entry = Record<string,string>;
export type StatForm = {required: string|null;fields:string[];columns:string[];version:number;completed:boolean;
 data:Record<string,string|Entry[]> & {rows?: Entry[]}};
export type Details = {
 revision:number;stage:string;name:string;code:string;expected:string;joined:string|null;can_act:boolean;
 config:Entry; corrections:Entry;declaration:string;proof?:Entry;forms:Record<string,StatForm>;
 summary:{completed:number;total:number;states:Record<string,{status:string}>};
 profile?:Record<string,Entry[]>;choices:Record<string,{id:string;name:string}[]>;assignment:Entry;work_email:string;
 documents:{key:string;label:string;codes:string[];original:boolean;status:string;
 versions:{id:string;code:string;extension:string;version:number;reason:string;status:string;original_seen:boolean}[]}[];
 letter?:{reference:string;status:string;revision:number;previewed:boolean};history?:{event:string;created_at:string}[];
 revisions?:{reference:string;status:string;revision:number;issued_at:string|null}[];
};
export type Result={username?:string;setup?:string};
export type Run=(op:string,fields?:Record<string,unknown>,extension?:string)=>void;
export function useJoining(token:string,menu:string,id:string){
 const portal=!!token;
 const path=portal?base+"joining/":HR+"/joining/"+menu+"/"+id+"/";
 const options=portal?access(token):{cache:"no-store" as const};
 const query=useQuery({queryKey:[portal?"restricted-onboarding":"hr-joining",path],
   queryFn:({signal})=>apiFetch<Details>(path,{...options,signal}),gcTime:0,retry:false,
   refetchOnWindowFocus:false,refetchOnReconnect:false});
 const mutation=useMutation({retry:false,gcTime:0,mutationFn:async({op,fields,extension}:{op:string;fields:Record<string,unknown>;extension?:string})=>{
   const payload:Record<string,unknown>={op,revision:query.data?.revision,...fields};
   const body=new FormData();
   if(fields.file) for(const [k,v] of Object.entries(payload))body.append(k,v instanceof File?v:String(v));
   const config={...options,method:"POST",...(fields.file?{body}:{json:payload})};
   if(!extension)return apiFetch<Result>(path,config);
   const blob=await apiFetch<Blob>(path,{...config,binary:true});
   const url=URL.createObjectURL(blob);
   const a=document.createElement("a");
   a.href=url;a.download="joining."+extension;a.click();
   window.setTimeout(()=>URL.revokeObjectURL(url),60000);
   return {} as Result;
 },onSuccess:async()=>{await query.refetch()}});
 const run:Run=(op,fields={},extension)=>mutation.mutate({op,fields,extension});
 return {query,mutation,run};
}
export type Joining=ReturnType<typeof useJoining>;
