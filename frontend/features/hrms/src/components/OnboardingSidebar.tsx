const sections = [
  "Personal Information", "Address Details", "Emergency Contacts", "Family Details",
  "Education", "Professional Training", "Previous Employment", "Skills & Languages",
  "Bank Details", "KYC Details", "Additional Information", "Professional References",
  "Documents Upload", "EPF Form", "ESIC Form", "Declaration & Submission",
];

export type Page = "Dashboard" | "Offer letter" | "Change password";

export function OnboardingSidebar({ page, select, logout, busy }: {
  page: Page; select: (next: Page) => void; logout: () => void; busy: boolean;
}) {
  function menu(label: Page) {
    return <button aria-current={page === label ? "page" : undefined} onClick={() => select(label)}>{label}</button>;
  }
  return <nav aria-label="Onboarding">
    {menu("Dashboard")}
    <details open>
      <summary>My Onboarding</summary>
      <p>Forms will open in a later stage.</p>
      {sections.map(label => <button key={label} disabled>{label}</button>)}
    </details>
    <details open>
      <summary>My Documents</summary>
      {menu("Offer letter")}
      <button disabled>Appointment letter</button>
    </details>
    {menu("Change password")}
    <button onClick={logout} disabled={busy}>Logout</button>
  </nav>;
}
