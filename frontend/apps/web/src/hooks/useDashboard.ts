import { useEffect, useState } from "react";
import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch, errorMessage } from "@platform/api-client";
import type { Me } from "@platform/auth";
import type { Navigation } from "../components/RoleSwitcher";
import { rows } from "../app/globalData";

type Day = { day: string; status: string; late: boolean; in: string; out: string };
type Calendar = { rows: Day[]; timezone?: string; punches?: {at:string}[]; companies?: {id:string; name:string; timezone:string}[] };
type Leave = {
  me:string;
  people:{id:string;name:string;company:string}[];
  requests: {id:string; employee:string; name:string; start:string; end:string; type:string; stage:string; returned:boolean; status:string; days:number}[];
  days: {request_id:string; date:string}[];
  holidays: {date:string;name:string;company_id:string;is_optional:boolean}[];
};
type Correction = {id:string;employee:string;date:string;requested_check_in:string;requested_check_out:string;status:string};
type Celebration = {id:string;title:string;kind:string;date:string};
const base = "/api/v1/hrms/";

function useRead<T>(me: Me, resource: string, menu: string, company: string, month = "") {
  return useQuery({
    queryKey: ["dashboard", me.user.id, me.active_assignment_id, resource, menu, company, month],
    enabled: !!company && !!menu, retry:false, gcTime:0,
    queryFn: ({signal}) => apiFetch<T>(base + resource + "/", {method:"POST", signal,
      json:{op:"read",menu,company,...(month ? {month:month+"-01",report:""} : {})}}),
  });
}

function localDate(now: Date, timeZone?: string) {
  return new Intl.DateTimeFormat("sv-SE", {timeZone}).format(now);
}

type Action = {kind:"punch"} | {kind:"leave-requests"|"attendance-regularizations"; id:string;
  decision:"approve"|"reject"; note:string};

export function useDashboardAction() {
  const client = useQueryClient();
  return useMutation({
    retry:false, gcTime:0,
    mutationFn: async (action: Action) => {
      if (action.kind === "punch") {
        await apiFetch(base+"attendance/punch/", {method:"POST"});
        return "Punch recorded.";
      }
      await apiFetch(base+action.kind+"/"+encodeURIComponent(action.id)+"/"+action.decision+"/",
        {method:"POST", json:{note:action.note}});
      return "Decision recorded.";
    },
    onSettled: async () => {
      await Promise.all(["dashboard","hrms"].map(key => client.invalidateQueries({queryKey:[key]})));
    },
  });
}

export function actionError(error: unknown) {
  return errorMessage(error);
}

function useResource<T>(me: Me, path: string, enabled: boolean) {
  return useQuery({
    queryKey: ["dashboard", me.user.id, me.active_assignment_id, path],
    queryFn: ({signal}) => apiFetch<T>("/api/v1/hrms/" + path, {signal}),
    enabled, retry: false, gcTime: 0,
  });
}

export function useHrmsData(me: Me, manage: boolean, personal: boolean, approvals: boolean,
  corrections:boolean, calendarAccess:boolean, celebrations:boolean, payroll:boolean) {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 60000);
    return () => window.clearInterval(timer);
  }, []);
  const [selected, choose] = useState("");
  const initial = now.toISOString().slice(0, 7);
  const list = useResource<Calendar>(me, "attendance-management/?month=" + initial + "-01", manage);
  const companies = list.data?.companies ?? [];
  const company = companies.find(c => c.id === selected) ?? companies[0];
  const own = useResource<Calendar>(me, "attendance/calendar/?month=" + initial + "-01", personal);
  const zone = company?.timezone || own.data?.timezone;
  const today = localDate(now, zone);
  const ownDay = localDate(now, own.data?.timezone);
  const ownMonth = ownDay.slice(0,7);
  const boundary = useResource<Calendar>(me, "attendance/calendar/?month=" + ownMonth + "-01", personal && ownMonth !== initial);
  const punches = ownMonth === initial ? own : boundary;
  async function confirmPunch() {
    const result = await punches.refetch();
    const data = result.data;
    if (result.isError || !data?.timezone || !data.punches || localDate(new Date(),data.timezone) !== ownDay) {
      throw new Error("Unable to verify today's punches. Refresh attendance.");
    }
    const count = data.punches.filter(p => p.at.slice(0,10) === ownDay).length;
    return window.confirm((count % 2 ? "Check out" : "Check in") + " now for your own account? (" + data.timezone + ")");
  }
  const anchor = new Date(today + "T12:00:00Z");
  const day = (offset: number) => new Date(anchor.getTime() + offset * 86400000).toISOString().slice(0,10);
  const month = today.slice(0,7);
  const source = manage ? "attendance-management/?company=" + encodeURIComponent(company?.id ?? "") + "&" : "attendance/calendar/?";
  const enabled = manage ? !!company : personal;
  const monthData = useResource<Calendar>(me, source + "month=" + month + "-01", enabled && (manage || month !== initial));
  const calendar = manage || month !== initial ? monthData : own;
  const previous = day(-6).slice(0,7);
  const prior = useResource<Calendar>(me, source + "month=" + previous + "-01", enabled && previous !== month);
  const companyId = company?.id ?? "";
  const year = today.slice(0,4);
  const last = day(6);
  const params = new URLSearchParams({mine:String(!approvals && !corrections),year});
  if (companyId) params.set("company", companyId);
  if (last.slice(0,4) !== year) params.set("end",last);
  const leave = useResource<Leave>(me, "leave-management/?" + params,
    (!manage || !!companyId) && (approvals || calendarAccess || corrections));
  const fixes = useQuery({
    queryKey:["dashboard",me.user.id,me.active_assignment_id,"corrections",companyId],
    enabled:corrections && !!leave.data, retry:false, gcTime:0,
    queryFn: async ({signal}) => {
      const items: Correction[] = [];
      for (let page=1; ; page++) {
        const data = await apiFetch<Correction[] | {results:Correction[];next:string|null}>(
          base+"attendance-regularizations/?status=pending&page_size=100&page="+page,{signal});
        if (Array.isArray(data)) return items.concat(data);
        items.push(...data.results);
        if (!data.next) return items;
      }
    },
  });
  const events = useRead<{rows:Celebration[]}>(me,"engagement-celebrations",
    celebrations ? "birthdays-work-anniversaries" : "",companyId);
  const pay = useRead<{cutoff?:string}>(me,"payroll-periods",payroll ? "payroll-dashboard" : "",companyId,month);
  const nextPay = useRead<{cutoff?:string}>(me,"payroll-periods",
    payroll && last.slice(0,7)!==month ? "payroll-dashboard" : "",companyId,last.slice(0,7));
  return {companies, company, choose, today, day, anchor, leave, zone, now, fixes, confirmPunch,
    events:events.data?.rows ?? [], cutoffs:[pay.data?.cutoff,nextPay.data?.cutoff],
    calendarError:events.isError || pay.isError || nextPay.isError || leave.isError,
    loading: list.isLoading || calendar.isLoading,
    records: calendar.data?.rows ? [...(prior.data?.rows ?? []), ...calendar.data.rows] : undefined};
}

export function useGlobalData(me: Me) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 60000);
    return () => window.clearInterval(timer);
  }, []);
  const assignment = me.active_assignment_id;
  const enabled = !!assignment && me.permissions.manage_access;
  const navigation = useQuery({
    queryKey: ["navigation", assignment], enabled,
    queryFn: ({signal}) => apiFetch<Navigation>("/api/access/navigation/", {signal}),
  });
  const global = enabled && navigation.data?.modules.find(m => m.code === "GLOBAL" || (!m.code && m.name === "Global"));
  function can(key: string, verb = "view") {
    return !!global && global.menus.some(menu => menu.subMenus.some((name, i) =>
      (menu.subMenuCodes?.[i] || name.toLowerCase().split(" ").join("-")) === key &&
      navigation.data?.actions[menu.subMenuIds[i]]?.includes(verb)));
  }
  const matrix = can("module-permission") && can("action-permission");
  const resources: [string,boolean,boolean][] = [
    ["users",can("users"),true], ["roles",can("roles"),false],
    ["modules",can("module-master"),false], ["menus",can("menu-master"),false],
    ["role-permissions",matrix,false], ["audit",can("roles"),true],
    ["user-roles",can("user-role-mapping") && can("role-hierarchy"),false],
  ];
  const [users,roles,modules,menus,rules,audit,grants] = useQueries({
    queries: resources.map(([key,allowed,paged]) => ({
      queryKey: ["dashboard",me.user.id,assignment,key],
      queryFn: ({signal}: {signal: AbortSignal}) => rows(key,signal,paged ? 1 : undefined),
      enabled: allowed, retry:false, gcTime:0,
    })),
  });
  const groups = roles.data?.items.filter(role => role.is_active === true);
  const members = new Map<string, Set<string>>();
  const ready = groups != null && grants.data != null;
  let expiring = 0;
  if (groups && grants.data) {
    for (const role of groups) members.set(role.id, new Set());
    for (const grant of grants.data.items) {
      const usersForRole = members.get(String(grant.role));
      if (!usersForRole || !grant.user || grant.is_active !== true || grant.revoked_at != null) continue;
      const start = Date.parse(String(grant.valid_from));
      const end = grant.expires_at == null ? Infinity : Date.parse(String(grant.expires_at));
      if (!(start <= now && now < end)) continue;
      usersForRole.add(String(grant.user));
      if (end <= now + 7 * 86400000) expiring++;
    }
  }
  const counts = ready ? groups?.map(role => ({role, count: members.get(role.id)?.size ?? 0})) : undefined;
  return {can,matrix,users,roles,modules,menus,rules,audit,grants,global,loading:navigation.isLoading,
    groups, counts, expiring: ready ? expiring : undefined};
}
