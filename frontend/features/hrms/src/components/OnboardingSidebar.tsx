import { sections, steps, type Section } from "../schemas/onboardingProfile";
import type { ProfileProgress } from "../types";

export type Page = "Dashboard" | "Offer letter" | "Change password" | Section | "Documents Upload" | "EPF Form" | "ESIC Form" | "Declaration & Submission" | "Appointment letter";

export function OnboardingSidebar({ page, select, logout, busy, progress }: {
  page: Page; select: (next: Page) => void; logout: () => void; busy: boolean;
  progress: ProfileProgress | undefined;
}) {
  function menu(label: Page) {
    return <button aria-current={page === label ? "page" : undefined} onClick={() => select(label)}>{label}</button>;
  }
  return <nav aria-label="Onboarding">
    {menu("Dashboard")}
    <details open>
      <summary>My Onboarding</summary>
      {steps.map(key => <button key={key} disabled={busy} aria-current={page === key ? "page" : undefined}
        onClick={() => select(key)}>{sections[key]}<br /><small>
          {(progress?.states[key]?.status ?? "not_started").replaceAll("_", " ")}
        </small></button>)}
      {menu("Documents Upload")}
      {menu("EPF Form")}
      {menu("ESIC Form")}
      {menu("Declaration & Submission")}
    </details>
    <details open>
      <summary>My Documents</summary>
      {menu("Offer letter")}
      {menu("Appointment letter")}
    </details>
    {menu("Change password")}
    <button onClick={logout} disabled={busy}>Logout</button>
  </nav>;
}
