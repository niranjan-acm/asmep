import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { HR, qs } from "../api";
import type { OfferSetup } from "../schemas/offer";
import type { OfferLetter } from "../types";

const url = HR + "/offers/";

export function useOffers(scope: string, application: string, page: number, search: string, status: string) {
  const suffix = qs({ application, page, search, status });
  return useQuery({
    queryKey: ["hrms", "offers", scope, suffix], gcTime: 0, retry: false,
    queryFn: ({ signal }) => apiFetch<{ results: OfferLetter[]; count: number; email_enabled: boolean }>(url + suffix, { signal }),
  });
}

export function useOfferSetup(scope: string, application: string) {
  return useQuery({
    queryKey: ["hrms", "offers", scope, "setup", application], gcTime: 0, retry: false,
    queryFn: ({ signal }) => apiFetch<OfferSetup>(url + "setup/" + qs({ application }), { signal }),
  });
}

export function useWriteOffer() {
  const client = useQueryClient();
  const navigate = useNavigate();
  return useMutation({
    mutationFn: ({ id, data }: { id?: string; data: object; redirect?: string | undefined }) =>
      apiFetch<OfferLetter>(url + (id ? id + "/decide/" : ""),
        { method: "POST", ...(data instanceof FormData ? { body: data } : { json: data }) }),
    retry: false, gcTime: 0,
    onSuccess: async (_, { redirect }) => {
      if (redirect) navigate(redirect);
      await Promise.all(["offers", "ctc", "job-applications", "selected-candidates", "applicants"].map(key =>
        client.invalidateQueries({ queryKey: ["hrms", key] })));
    },
  });
}

export function useOfferFile(id: string) {
  return useMutation({
    mutationFn: (kind: string) => apiFetch<Blob>(url + id + "/file/" + kind + "/", { binary: true }),
    gcTime: 0, retry: false,
  });
}
