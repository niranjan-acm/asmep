import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import type { Page } from "./types";

export const HR = "/api/v1/hrms";
type Params = Record<string, string | number | boolean | undefined | null>;

export function qs(p: Params = {}): string {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== null && v !== "") s.set(k, String(v));
  const t = s.toString();
  return t ? `?${t}` : "";
}

/** List endpoint -> array. `resource` is the path after /api/v1/hrms/ */
export function useList<T>(resource: string, params: Params = {}, enabled = true) {
  return useQuery({
    queryKey: ["hrms", resource, params],
    queryFn: () => apiFetch<Page<T>>(`${HR}/${resource}/${qs({ page_size: 200, ...params })}`),
    select: (d) => d.results,
    enabled,
  });
}

export function useDetail<T>(resource: string, id: string | undefined) {
  return useQuery({
    queryKey: ["hrms", resource, "detail", id],
    queryFn: () => apiFetch<T>(`${HR}/${resource}/${id}/`),
    enabled: !!id,
  });
}

/** Mutation that refreshes the listed resources afterwards. */
export function useAction<V, R = unknown>(fn: (v: V) => Promise<R>, refresh: string[] = []) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => { for (const r of refresh) void qc.invalidateQueries({ queryKey: ["hrms", r] }); },
  });
}
