import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { HR, qs } from "../api";
import { useAccess } from "../components/common";
import type { Attendance, Employee, Page } from "../types";
import { fmtTime, monthRange } from "../format";

export type Day = {
  employee: string; code: string; name: string; day: string; status: string; mode: string;
  in: string; out: string; minutes: number; breaks: number; early: number; late: boolean;
  overtime: number; approved: number;
};
export type Punch = { at: string; source: string };
type Choice = { id: string; name: string };
type Policy = { location_id: string | null; effective: string; start: string; end: string;
  half: number; full: number; grace: number; window: number };
export type Dashboard = {
  companies: (Choice & {timezone: string})[]; locations: Choice[]; policies: Policy[];
  rows: Day[]; locked: boolean;
};
export type Run = (op: string, data: object) => void;
const base = HR + "/attendance-management/";

function useScope() {
  const { me } = useAccess();
  return [me?.user.id, me?.active_assignment_id];
}

export function useCalendar(month: string, enabled: boolean) {
  return useQuery({
    queryKey: ["hrms", "attendance", "calendar", ...useScope(), month],
    queryFn: ({signal}) => apiFetch<{rows: Day[]; punches: Punch[]; timezone: string}>(
      HR + "/attendance/calendar/" + qs({month: month + "-01"}), {signal}),
    enabled: enabled && !!month, gcTime: 0, retry: false,
  });
}

async function collect<T>(resource: string, params: Record<string, string>, signal: AbortSignal) {
  const rows: T[] = [];
  for (let page = 1; ; page++) {
    const result = await apiFetch<Page<T>>(HR + "/" + resource + "/" + qs({...params, page, page_size: 200}), {signal});
    rows.push(...result.results);
    if (rows.length >= result.count || !result.results.length) return rows;
  }
}

export function useRecordedDays(from: string, to: string, enabled = true) {
  return useQuery({
    queryKey: ["hrms", "attendance", "records", ...useScope(), from, to],
    queryFn: ({signal}) => collect<Attendance>("attendance", {date_from: from, date_to: to}, signal),
    enabled: enabled && !!from && !!to && from <= to, retry: false, gcTime: 0,
  });
}

export function useReportDays(month: string, enabled: boolean) {
  const {from, to} = monthRange(month);
  const records = useRecordedDays(from, to, enabled);
  const days: Day[] = (records.data ?? []).map(r => ({
    employee:r.employee, code:r.employee_code, name:r.employee_name, day:r.date,
    status:r.status, mode:r.work_mode, in:fmtTime(r.check_in), out:fmtTime(r.check_out),
    minutes:r.work_minutes, breaks:r.break_minutes, early:r.early_minutes, late:r.is_late,
    overtime:r.overtime_minutes, approved:r.approved_overtime,
  }));
  return {...records, days};
}

export function useDepartments(company: string, enabled: boolean) {
  const { can } = useAccess();
  return useQuery({
    queryKey: ["hrms","attendance-departments", ...useScope(), company],
    enabled: enabled && !!company && can("employee.view"), retry: false, gcTime: 0,
    queryFn: async ({signal}) => {
      const people = await collect<Employee>("employees", {company}, signal);
      return new Map(people.filter(p => p.company === company).map(p => [p.id, p.department_name || "Unassigned"]));
    },
  });
}

export function useDashboard(company: string, month: string, enabled = true) {
  const client = useQueryClient();
  const params = {company, month: month + "-01"};
  const query = useQuery({
    queryKey: ["hrms", "attendance", "management", ...useScope(), params],
    queryFn: ({signal}) => apiFetch<Dashboard>(base + qs(params), {signal}),
    enabled,
    gcTime: 0, retry: false,
  });
  const save = useMutation({
    mutationFn: async ({op, data}: {op: string; data: object}) => {
      if (data instanceof FormData) {
        data.set("company", company);
        data.set("op", op);
        return await apiFetch<{created: number; duplicates: number}>(base, {method: "POST", body: data});
      }
      return await apiFetch<{saved: boolean}>(base, {method: "POST", json: {company, op, ...data}});
    },
    retry: false, gcTime: 0,
    onSuccess: () => client.invalidateQueries({queryKey: ["hrms", "attendance"]}),
  });
  const download = useMutation({
    mutationFn: () => apiFetch<Blob>(base + qs({...params, export: true}), {binary: true}),
    onSuccess: blob => {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "attendance-" + month + ".xlsx";
      link.click();
      URL.revokeObjectURL(link.href);
    },
  });
  return {query, save, download};
}

export function useDeviceAction() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({id, json}: {id?: string; json: object}) =>
      apiFetch<{api_key?: string}>(HR + "/biometric-devices/" + (id ? id + "/" : ""),
        {method: id ? "PATCH" : "POST", json}),
    retry: false, gcTime: 0,
    onSuccess: () => client.invalidateQueries({queryKey: ["hrms", "biometric-devices"]}),
  });
}
