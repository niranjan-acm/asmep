import { post } from "@platform/api-client";
import { useMutation, useQuery } from "@tanstack/react-query";
import { HR } from "../api";
import type { Result, Workspace } from "../schemas/compliance";

export function useCompliance(scope: string, resource: string, menu: string, company: string) {
  const path = HR + "/" + resource + "/";
  const query = useQuery({
    queryKey: ["compliance", scope, menu, company],
    queryFn: () => post<Workspace>(path, { menu, company: company || undefined, op: "read" }),
    gcTime: 0,
    retry: false,
    refetchInterval: menu === "confidential-posh-workflow" ? 30000 : false,
  });
  const write = useMutation({
    gcTime: 0,
    mutationFn: ({ op, payload }: { op: string; payload: Record<string, string> }) =>
      post<Result>(path, { menu, company: query.data?.company, op, payload }),
    onSettled: async () => { await query.refetch(); },
  });
  return { query, write };
}

export function saveFile(result: Result) {
  if (!result.data || !result.filename) return;
  const bytes = Uint8Array.from(atob(result.data), c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes]));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = result.filename;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
