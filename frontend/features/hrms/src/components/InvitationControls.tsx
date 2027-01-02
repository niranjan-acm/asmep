import { displayTimestamp } from "@platform/ui";
import { apiFetch } from "@platform/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { HR } from "../api";
import type { InvitationInfo, OnboardingRow } from "../types";
import { ErrorNote, useAccess } from "./common";

export function InvitationControls({ row, scope }: { row: OnboardingRow; scope: string }) {
  const { can } = useAccess();
  const client = useQueryClient();
  const base = HR + "/onboarding-cases/" + row.id + "/";
  const query = useQuery({
    queryKey: ["hrms", "onboarding-cases", scope, row.id, "invitation"], gcTime: 0, retry: false,
    queryFn: ({ signal }) => apiFetch<InvitationInfo>(base + "invitation/", { signal }),
  });
  const command = useMutation({
    mutationFn: (operation: string) =>
      apiFetch<{ status: string; preview_url?: string }>(base + "manage-invitation/",
        { method: "POST", json: { operation } }),
    retry: false, gcTime: 0,
    onSuccess: () => client.invalidateQueries({ queryKey: ["hrms", "onboarding-cases", scope, row.id] }),
  });
  const data = query.data;
  if (!data) return query.isLoading ? <p>Loading invitation…</p> : <ErrorNote error={query.error} />;
  const first = data.status === "not_sent";
  const submit = () => {
    const warning = first ? "" : "This invalidates the previous link and all active onboarding sessions. ";
    if (window.confirm(warning + (data.preview ? "Create a local preview?" : "Send to " + data.email + "?"))) {
      command.mutate(first ? "send" : "resend");
    }
  };
  return <fieldset disabled={query.isFetching || command.isPending}>
    <legend>Restricted onboarding access</legend>
    <p>{data.email} · <strong>{data.status.replaceAll("_", " ")}</strong></p>
    {data.accepted_at && <p>Password set on {displayTimestamp(data.accepted_at)}</p>}
    {data.expires_at && ["sent","preview","expired"].includes(data.status) &&
      <p>Link expiry {displayTimestamp(data.expires_at)}</p>}
    {data.status === "failed" && <p role="alert">Delivery failed. Check email settings before resending.</p>}
    {row.status === "initiated" && can("onboarding.approve") && <>
      {data.preview && <p>Local preview only. No email will be sent.</p>}
      {!data.enabled && <p>Invitation delivery is disabled. Contact the administrator.</p>}
      <div className="iv-bar">
        <button className="iv-primary" disabled={!data.enabled} onClick={submit}>
          {first ? "Send invitation" : "Resend invitation"}
        </button>
        {!first && data.status !== "revoked" && <button onClick={() => {
          if (window.confirm("Revoke the invitation and all restricted sessions?")) command.mutate("revoke");
        }}>Revoke access</button>}
      </div>
      {data.status === "preview" && command.data?.preview_url &&
        <a target="_blank" rel="noopener noreferrer" href={command.data.preview_url}>Open local invitation preview</a>}
    </>}
    <ErrorNote error={query.error ?? command.error} />
    <details><summary>Invitation history</summary>
      {!data.history.length && <p>No activity yet.</p>}
      {data.history.map(item => <p key={item.created_at}>{displayTimestamp(item.created_at)} · {item.event.replaceAll("_", " ")}</p>)}
    </details>
  </fieldset>;
}
