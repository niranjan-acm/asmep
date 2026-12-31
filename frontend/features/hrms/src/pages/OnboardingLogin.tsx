import { errorMessage } from "@platform/api-client";
import { useState } from "react";
import { usePortalEntry } from "../hooks/useOnboarding";
import { credentials } from "../schemas/onboarding";

export function OnboardingLogin({ enter }: { enter: (session: string) => void }) {
  const request = usePortalEntry(enter);
  const [error, setError] = useState("");
  return <form onSubmit={event => {
    event.preventDefault();
    const result = credentials.safeParse(Object.fromEntries(new FormData(event.currentTarget)));
    if (!result.success) return setError(result.error.issues[0]?.message ?? "Check your login details.");
    setError("");
    request.mutate({ path: "login", json: result.data });
  }}>
    <h1>My Onboarding</h1>
    <p>Use the login ID in your invitation. For first-time access, open the link sent by HR.</p>
    <label>Login ID<input name="login" autoComplete="username" required maxLength={100} /></label>
    <label>Password<input name="password" type="password" autoComplete="current-password" required maxLength={128} /></label>
    {(error || request.error) && <p role="alert">{error || errorMessage(request.error)}</p>}
    <button disabled={request.isPending} type="submit">Sign in</button>
    <p>Forgot your password? Contact HR for a new invitation.</p>
    <a href="/">Regular employee sign-in</a>
  </form>;
}
