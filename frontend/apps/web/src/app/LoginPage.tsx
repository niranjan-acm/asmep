import { useAuth } from "@platform/auth";
import { errorMessage } from "@platform/api-client";
import { Button, Field, Input, Notice, Panel } from "@platform/ui";
import { useState, type FormEvent } from "react";

export function LoginPage() {
  const { signIn } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await signIn(username.trim(), password);
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <main className="login">
      <Panel title="Sign in to Company Platform">
        <form className="stack" onSubmit={submit}>
          {error && <Notice tone="bad">{error}</Notice>}
          <Field label="Username">
            <Input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" autoFocus required />
          </Field>
          <Field label="Password">
            <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          </Field>
          <Button variant="primary" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
          {import.meta.env.DEV && (
            <p className="muted">Demo accounts: hr1, manager1, emp1 (password Demo@12345).</p>
          )}
        </form>
      </Panel>
    </main>
  );
}
