import { errorMessage } from "@platform/api-client";
import { useState } from "react";
import { usePortalEntry } from "../hooks/useOnboarding";
import { newPassword } from "../schemas/onboarding";

export function PasswordForm({ change, submit, pending, error }: {
  change: boolean; submit: (password: string, current: string) => void; pending: boolean; error: unknown;
}) {
  const [issue, setIssue] = useState("");
  return <form onSubmit={event => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const result = newPassword.safeParse(Object.fromEntries(values));
    if (!result.success) return setIssue(result.error.issues[0]?.message ?? "Review your password.");
    setIssue("");
    submit(result.data.password, String(values.get("current") ?? ""));
  }}>
    <h1>{change ? "Change password" : "Welcome to My Onboarding"}</h1>
    <p>Use at least eight characters. Avoid common passwords and all-numeric passwords.</p>
    {change && <label>Current password<input type="password" name="current" required autoComplete="current-password" /></label>}
    <label>New password<input name="password" required type="password" maxLength={128} autoComplete="new-password" /></label>
    <label>Confirm password<input name="confirm" required type="password" maxLength={128} autoComplete="new-password" /></label>
    {(issue || !!error) && <p role="alert">{issue || errorMessage(error)}</p>}
    <button disabled={pending} type="submit">{change ? "Change password" : "Set password and continue"}</button>
  </form>;
}

export function OnboardingInvitation({ token, enter }: { token: string; enter: (session: string) => void }) {
  const request = usePortalEntry(enter);
  return <>
    <PasswordForm change={false} pending={request.isPending} error={request.error}
      submit={password => request.mutate({ path: "accept", json: { token, password } })} />
    <p>Expired link? Ask HR to resend your invitation.</p>
    <a href="/onboarding">Already registered? Sign in</a>
  </>;
}
