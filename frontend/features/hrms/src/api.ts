import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import type {
  ApplicationEvent, InterviewOptions, CTCSetup, CTCWorkspace, CTCSnapshot,
  CandidateDetail, CandidateSummary, ResumePreview,
  Job, VacancyEvent, VacancyOptions,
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

export function useVacancyList(scope: string, manage: boolean) {
  return useQuery({
    queryKey: ["hrms", "jobs", scope, manage],
    queryFn: async ({ signal }) => {
      const rows: Job[] = [];
      for (let page = 1; ; page++) {
        const batch = await apiFetch<Page<Job>>(HR + "/jobs/" + qs({ page, page_size: 100 }), { signal });
        rows.push(...batch.results);
        if (!batch.results.length || rows.length >= batch.count) return rows;
      }
    },
  });
}

export function useVacancyOptions(scope: string, enabled: boolean) {
  return useQuery({
    queryKey: ["hrms", "vacancy-choices", scope],
    queryFn: ({ signal }) => apiFetch<VacancyOptions>(HR + "/jobs/choices/", { signal }),
    enabled,
  });
}

export function useVacancyHistory(scope: string, id?: string) {
  return useQuery({
    queryKey: ["hrms", "jobs", "history", scope, id],
    queryFn: ({ signal }) => apiFetch<VacancyEvent[]>(HR + "/jobs/" + id + "/history/", { signal }),
    enabled: !!id,
  });
}

export function useVacancyWrite() {
  return useAction<{ id?: string; action?: "open" | "close"; values?: object }, Job>(
    ({ id, action, values }) => {
      const path = HR + "/jobs/" + (id ? id + "/" : "") + (action ? action + "/" : "");
      return apiFetch<Job>(path, { method: id && !action ? "PATCH" : "POST", json: values ?? {} });
    },
    ["jobs"],
  );
}

const candidatesUrl = HR + "/candidates/";

export function useCandidates(scope: string, search: string, status: string, page: number) {
  return useQuery({
    queryKey: ["hrms", "candidates", scope, search, status, page],
    queryFn: ({ signal }) => apiFetch<Page<CandidateSummary>>(
      candidatesUrl + qs({ search, status, page, page_size: 15 }), { signal },
    ),
    gcTime: 0, retry: false,
  });
}

export function useCandidate(scope: string, id: string) {
  return useQuery({
    queryKey: ["hrms", "candidates", scope, id],
    queryFn: ({ signal }) => apiFetch<CandidateDetail>(candidatesUrl + id + "/", { signal }),
    enabled: !!id, gcTime: 0, retry: false,
  });
}

export function useCandidateOptions(scope: string) {
  return useQuery({
    queryKey: ["hrms", "candidate-choices", scope],
    queryFn: ({ signal }) => apiFetch<VacancyOptions>(candidatesUrl + "choices/", { signal }),
    gcTime: 0,
  });
}

export function useCandidateSave() {
  const client = useQueryClient();
  return useMutation({
    retry: false, gcTime: 0,
    mutationFn: ({ id, payload, resume }: { id?: string; payload: object; resume?: File }) => {
      const body = new FormData();
      body.append("payload", JSON.stringify(payload));
      if (resume) body.append("resume", resume);
      return apiFetch<CandidateDetail>(candidatesUrl + (id ? id + "/" : ""), {
        method: id ? "PATCH" : "POST", body,
      });
    },
    onSuccess: () => {
      for (const key of ["applicants", "candidates"]) void client.invalidateQueries({ queryKey: ["hrms", key] });
    },
  });
}

export function useCandidateDuplicates() {
  return useMutation({
    mutationFn: (json: { email: string; phone: string; exclude?: string }) =>
      apiFetch<CandidateSummary[]>(candidatesUrl + "duplicates/", { method: "POST", json }),
    gcTime: 0, retry: false,
  });
}

export function useResumePreview() {
  return useMutation({
    mutationFn: (resume: File) => {
      const body = new FormData();
      body.append("resume", resume);
      return apiFetch<ResumePreview>(candidatesUrl + "parse-resume/", { method: "POST", body });
    },
    gcTime: 0, retry: false,
  });
}

export function useResumeFile() {
  return useMutation({
    mutationFn: ({ id, version }: { id: string; version: number }) =>
      apiFetch<Blob>(candidatesUrl + id + "/resumes/" + version + "/", { binary: true }),
    gcTime: 0, retry: false,
  });
}

export function useRecruitmentPage<T>(scope: string, resource: string, params: Params) {
  return useQuery({
    queryKey: ["hrms", resource, scope, params],
    queryFn: ({ signal }) => apiFetch<Page<T>>(HR + "/" + resource + "/" + qs({ ...params, page_size: 15 }), { signal }),
    retry: false, gcTime: 0,
  });
}

export function useInterviewOptions(scope: string) {
  return useQuery({
    queryKey: ["hrms", "interview-options", scope],
    queryFn: ({ signal }) => apiFetch<InterviewOptions>(HR + "/interviews/choices/", { signal }),
    retry: false, gcTime: 0,
  });
}

export function useApplicationHistory(scope: string, id: string) {
  return useQuery({
    queryKey: ["hrms", "job-applications", scope, id, "timeline"],
    queryFn: ({ signal }) => apiFetch<ApplicationEvent[]>(HR + "/job-applications/" + id + "/timeline/", { signal }),
    gcTime: 0, retry: false,
  });
}

export function useInterviewAction() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ path, json }: { path: string; json: object }) =>
      apiFetch<unknown>(HR + "/" + path, { method: "POST", json }),
    retry: false, gcTime: 0,
    onSuccess: async () => {
      await Promise.all(["interviews", "my-interviews", "job-applications", "selected-candidates", "applicants", "candidates"]
        .map((name) => client.invalidateQueries({ queryKey: ["hrms", name] })));
    },
  });
}

export function useCTCSetup(scope: string) {
  return useQuery({
    queryKey: ["hrms", "ctc", scope, "configurations"],
    queryFn: ({ signal }) => apiFetch<CTCSetup>(HR + "/ctc-configurations/", { signal }),
    retry: false, gcTime: 0,
  });
}

export function useCTCWorkspace(scope: string, application: string) {
  return useQuery({
    queryKey: ["hrms", "ctc", scope, application],
    queryFn: ({ signal }) => apiFetch<CTCWorkspace>(HR + "/ctc-proposals/" + qs({ application }), { signal }),
    retry: false, gcTime: 0,
  });
}

export function useCTCPreview() {
  return useMutation({
    mutationFn: (json: object) => apiFetch<CTCSnapshot>(HR + "/ctc-proposals/preview/", { method: "POST", json }),
    gcTime: 0, retry: false,
  });
}

export function useCTCWrite() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ path, json }: { path: string; json: object }) =>
      apiFetch<unknown>(HR + "/" + path, { method: "POST", json }),
    gcTime: 0, retry: false,
    onSuccess: () => client.invalidateQueries({ queryKey: ["hrms", "ctc"] }),
  });
}
