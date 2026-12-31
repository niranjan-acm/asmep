import { useAuth } from "@platform/auth";
import { errorMessage, post } from "@platform/api-client";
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

  const [code, setCode] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (forgotOpen) {
        await post("/api/v1/hrms/reset-password/", {username:username.trim(),token:code.trim(),new_password:password});
        setCode("");
        setForgotOpen(false);
      }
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
            <h1>{forgotOpen ? "Choose a new password" : "Sign in to your account"}</h1>
            <p>{forgotOpen ? "Request a one-time reset code from your Super Admin." : "Enter your work credentials to continue."}</p>
          </header>
          <form className="login-form" onSubmit={submit}>
            {error && <Notice tone="bad">{error}</Notice>}
            <Field label="Username">
              <Input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" placeholder="Enter your username" autoFocus required />
            </Field>
            {forgotOpen && <Field label="Reset code"><Input required type="password" autoComplete="one-time-code" value={code} onChange={e=>setCode(e.target.value)} /></Field>}
            <Field label={forgotOpen ? "New password" : "Password"}>
              <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={forgotOpen ? "new-password" : "current-password"} placeholder="Enter your password" required />
            </Field>
            <div className="login-options">
              <label className="remember-me">
                <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
                <span>Remember me</span>
              </label>
              <button type="button" className="forgot-password" disabled={busy} onClick={() => {setPassword("");setCode("");setError(null);setForgotOpen(!forgotOpen)}}>{forgotOpen ? "Back to sign in" : "Forgot password?"}</button>
            </div>

            <Button variant="primary" type="submit" disabled={busy}>{busy ? "Please wait…" : forgotOpen ? "Reset and sign in" : "Sign in"}</Button>
            <a href="/onboarding">Sign in to My Onboarding</a>
            {import.meta.env.DEV && <p className="login-demo-note">Demo: hr1, manager1 or emp1 · Password: Demo@12345</p>}
          </form>
        </div>
      </section>
    </main>
  );
}
