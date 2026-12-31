import type { PortalProfile } from "../types";

export function OnboardingDashboard({ profile }: { profile: PortalProfile }) {
  return <>
    <h1>Welcome, {profile.name}</h1>
    <p>{profile.company} · {profile.position}</p>
    <section>
      <h2>Pre-Onboarding</h2>
      <p>Employee code <strong>{profile.code}</strong></p>
      <p>Expected joining <strong>{profile.joining}</strong></p>
      <p>Login ID <strong>{profile.login}</strong></p>
      <p>Keep this ID for your next visit.</p>
    </section>
    <h2>Next steps</h2>
    <p>Review your offer under My Documents. HR will let you know when joining forms are available.</p>
  </>;
}
