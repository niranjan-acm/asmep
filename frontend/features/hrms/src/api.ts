import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import type {
  EmployeeImportMode, EmployeeImportPreview, ImportBatch, ImportDetail, ImportOutcome, Page,
} from "./types";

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

interface WorkbookInput {
  companyId: string;
  mode: EmployeeImportMode;
  file: File;
}

function workbookBody(input: WorkbookInput) {
  const body = new FormData();
  body.append("company_id", input.companyId);
  body.append("import_mode", input.mode);
  body.append("file", input.file);
  return body;
}

const historyKey = ["hrms", "import-history"] as const;

export function useEmployeeImportPreview() {
  const qc = useQueryClient();
  return useMutation({
    retry: false,
    gcTime: 0,
    onSuccess: () => { void qc.invalidateQueries({ queryKey: historyKey }); },
    mutationFn: (input: WorkbookInput & { key: string }) => {
      const body = workbookBody(input);
      body.append("idempotency_key", input.key);
      return apiFetch<EmployeeImportPreview>(HR + "/employees/import-preview/", {
        method: "POST",
        body,
      });
    },
  });
}

export function useConfirmImport() {
  const qc = useQueryClient();
  return useMutation({
    retry: false, gcTime: 0,
    mutationFn: (input: WorkbookInput & { batchId: string }) => {
      const body = workbookBody(input);
      body.append("batch_id", input.batchId);
      body.append("confirmed", "true");
      return apiFetch<ImportOutcome>(HR + "/employees/import-confirm/", { method: "POST", body });
    },
    onSettled: () => {
      void qc.invalidateQueries({ queryKey: historyKey });
      void qc.invalidateQueries({ queryKey: ["hrms", "employees"] });
    },
  });
}

export function useCancelImport() {
  const qc = useQueryClient();
  return useMutation({
    retry: false, gcTime: 0,
    mutationFn: (json: { batch_id: string; company_id: string }) =>
      apiFetch<{ batch_id: string; status: string }>(HR + "/employees/import-cancel/", {
        method: "POST", json,
      }),
    onSettled: () => { void qc.invalidateQueries({ queryKey: historyKey }); },
  });
}

export function useImportHistory(scope: string, params: Params, enabled: boolean) {
  return useQuery({
    queryKey: [...historyKey, scope, params],
    queryFn: ({ signal }) =>
      apiFetch<Page<ImportBatch>>(HR + "/employees/import-history/" + qs(params), { signal }),
    enabled, gcTime: 0, retry: false,
  });
}

export function useImportDetail(scope: string, batchId: string, page: number) {
  return useQuery({
    queryKey: [...historyKey, scope, batchId, page],
    queryFn: ({ signal }) => apiFetch<ImportDetail>(
      HR + "/employees/import-history/" + encodeURIComponent(batchId) + "/" +
        qs({ page, page_size: 25 }), { signal },
    ),
    enabled: !!batchId, gcTime: 0, retry: false,
    refetchInterval: (query) => query.state.data?.batch.status === "processing" ? 3000 : false,
  });
}

export function useEmployeeTemplateDownload() {
  return useMutation({
    retry: false,
    mutationFn: async (companyId: string) => {
      const path = HR + "/employees/import-template/" + qs({ company_id: companyId });
      const file = await apiFetch<Blob>(path, { binary: true });
      if (!file.size || file.type !== "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet") {
        throw new Error("The server did not return an Excel template. Please try again.");
      }
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      try {
        link.href = url;
        link.download = "ASMEP_Employee_Import_v1.0.xlsx";
        document.body.appendChild(link);
        link.click();
      } finally {
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
    },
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
