import { useAuth } from "@platform/auth";
import { errorMessage } from "@platform/api-client";
import { Button, Field, Input, Notice } from "@platform/ui";
import { useState, type FormEvent } from "react";

export function LoginPage() {
  const { signIn } = useAuth();
  const [remember, setRemember] = useState(() => localStorage.getItem("remember_username") === "1");
  const [username, setUsername] = useState(() => remember ? (localStorage.getItem("remembered_username") ?? "") : "");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [forgotOpen, setForgotOpen] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await signIn(username.trim(), password);
      if (remember) {
        localStorage.setItem("remember_username", "1");
        localStorage.setItem("remembered_username", username.trim());
      } else {
        localStorage.removeItem("remember_username");
        localStorage.removeItem("remembered_username");
      }
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-story" aria-label="ASMEP overview">
        <div className="login-brand">
          <span className="login-brand-mark" aria-hidden="true">A</span>
          <div><strong>ASMEP</strong><small>Company Platform</small></div>
        </div>
        <div className="login-story-copy">
          <span className="login-eyebrow">People and operations</span>
          <h1>One workspace for a better working day.</h1>
          <p>Manage HR services, approvals, attendance and employee information from one secure place.</p>
        </div>
        <div className="login-story-grid" aria-hidden="true">
          <span /><span /><span /><span />
        </div>
      </section>

      <section className="login-form-area">
        <div className="login-form-wrap">
          <div className="login-mobile-brand">
            <span className="login-brand-mark" aria-hidden="true">A</span>
            <strong>ASMEP</strong>
          </div>
          <header className="login-form-head">
            <span>Welcome back</span>
            <h1>Sign in to your account</h1>
            <p>Enter your work credentials to continue.</p>
          </header>
          <form className="login-form" onSubmit={submit}>
            {error && <Notice tone="bad">{error}</Notice>}
            <Field label="Username">
              <Input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" placeholder="Enter your username" autoFocus required />
            </Field>
            <Field label="Password">
              <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" placeholder="Enter your password" required />
            </Field>
            <div className="login-options">
              <label className="remember-me">
                <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
                <span>Remember me</span>
              </label>
              <button type="button" className="forgot-password" onClick={() => setForgotOpen((open) => !open)}>Forgot password?</button>
            </div>
            {forgotOpen && <Notice tone="info">Please contact HR or your system administrator to reset your password.</Notice>}
            <Button variant="primary" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
            {import.meta.env.DEV && <p className="login-demo-note">Demo: hr1, manager1 or emp1 · Password: Demo@12345</p>}
          </form>
        </div>
      </section>
    </main>
  );
}
