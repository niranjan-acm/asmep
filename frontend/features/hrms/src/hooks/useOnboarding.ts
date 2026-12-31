import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery } from "@tanstack/react-query";
import { HR } from "../api";
import type { PortalProfile } from "../types";

export const base = HR + "/onboarding-portal/";
const isolated = { skipAuth: true, credentials: "omit", cache: "no-store" } as const;

export function access(token: string) {
  return { ...isolated, headers: { Authorization: "Onboarding " + token } };
}

export function usePortalEntry(enter: (token: string) => void) {
  return useMutation({
    mutationFn: ({ path, json }: { path: "accept" | "login"; json: object }) =>
      apiFetch<{ session: string }>(base + path + "/", { ...isolated, method: "POST", json }),
    onSuccess: data => enter(data.session), gcTime: 0, retry: false,
  });
}

export function usePortal(token: string, exit: (message: string) => void) {
  const profile = useQuery({
    queryKey: ["restricted-onboarding", "profile"], enabled: !!token,
    queryFn: ({ signal }) => apiFetch<PortalProfile>(base + "profile/", { ...access(token), signal }),
    refetchInterval: 30000, refetchOnWindowFocus: "always", staleTime: 0, gcTime: 0, retry: false,
  });
  const change = useMutation({
    mutationFn: (json: object) => apiFetch(base + "password/", { ...access(token), method: "POST", json }),
    onSuccess: () => exit("Password changed. Sign in again."), gcTime: 0, retry: false,
  });
  const logout = useMutation({
    mutationFn: () => apiFetch(base + "logout/", { ...access(token), method: "POST" }),
    onSuccess: () => exit("Signed out."),
    onError: () => exit("Signed out locally. Server sign-out could not be confirmed."),
    gcTime: 0, retry: false,
  });
  const offer = useMutation({
    mutationFn: () => apiFetch<Blob>(base + "offer/", { ...access(token), binary: true }),
    onSuccess: blob => {
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "Offer Letter.pdf";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    }, gcTime: 0, retry: false,
  });
  return { profile, change, logout, offer };
}
