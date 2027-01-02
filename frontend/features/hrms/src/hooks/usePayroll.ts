import { post } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { HR } from "../api";
import { periodCommand, type Row, type Workspace } from "../schemas/payroll";

type Download = { filename: string; data: string };

function saveFile(file: Download) {
  const bytes = Uint8Array.from(atob(file.data), c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes]));
  const link = document.createElement("a");
  link.href = url;
  link.download = file.filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function usePayslipPdf() {
  return useMutation({
    mutationFn: (id: string) => post<Download>(HR + "/payslips/" + id + "/document/", {}),
    onSuccess: saveFile,
  });
}

export function usePayroll(scope: string, resource: string, menu: string, month: string, company: string, report: string, employee: string) {
  const client = useQueryClient();
  const path = HR + "/payroll-" + resource + "/";
  const base = { menu, month: month + "-01", company: company || undefined, report, employee: employee || undefined };
  const query = useQuery({
    queryKey: ["payroll", scope, resource, base],
    enabled: Boolean(month),
    queryFn: () => post<Workspace>(path, { ...base, op: "read" }),
  });
  const write = useMutation({
    mutationFn: async (data: Row) => {
      const payload = periodCommand.parse({ ...base, ...data, version: query.data?.version ?? 0 });
      return post<Partial<Download>>(path, payload);
    },
    onSuccess: async result => {
      if (result.data && result.filename) return saveFile({data: result.data, filename: result.filename});
      await Promise.all(["payroll", "payslips", "salary-structures"].map(key =>
        client.invalidateQueries({queryKey: [key]})
      ));
    },
  });
  return { query, write };
}
