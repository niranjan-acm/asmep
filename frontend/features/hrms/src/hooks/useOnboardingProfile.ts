import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@platform/api-client";
import { access, base } from "./useOnboarding";
import type { Section } from "../schemas/onboardingProfile";
import type { ProfileProgress, ProfileForm, ProfileRows } from "../types";

const root = ["restricted-onboarding", "progress"];
const policy = { gcTime: 0, retry: false, refetchOnWindowFocus: false } as const;

export function useProgress(token: string) {
  return useQuery({ ...policy, queryKey: root, enabled: !!token,
    queryFn: ({ signal }) => apiFetch<ProfileProgress>(base + "progress/", { ...access(token), signal }),
  });
}

export function useSection(token: string, section: Section) {
  const client = useQueryClient();
  const queryKey = ["restricted-onboarding", "section", section];
  const form = useQuery({ ...policy, queryKey, refetchOnReconnect: false,
    queryFn: ({ signal }) => apiFetch<ProfileForm>(base + "sections/" + section + "/", { ...access(token), signal }),
  });
  const save = useMutation({
    gcTime: 0, retry: false,
    mutationFn: (payload: { data: ProfileRows; operation: "draft" | "complete" | "skip"; revision: number }) =>
      apiFetch<ProfileProgress>(base + "save-section/", { ...access(token), method: "POST", json: { section, ...payload } }),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: root });
      if (section === "personal") await client.invalidateQueries({ queryKey: ["restricted-onboarding", "profile"] });
      await client.invalidateQueries({ queryKey });
    },
  });
  return { form, save };
}
