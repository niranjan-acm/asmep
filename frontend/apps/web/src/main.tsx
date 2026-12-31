
import { apiFetch } from "@platform/api-client";
import { AuthProvider, type Me } from "@platform/auth";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import "./styles/required.css";
import "./styles/forms.css";
import { App } from "./app/App";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false, staleTime: 15_000 } },
});
window.addEventListener("pf:logout", () => queryClient.clear());

const loadProfile = async () => {
  const profile = await apiFetch<Me>("/api/v1/hrms/me/");
  const employee = profile.employee;
  if (employee?.profile_photo) {
    try {
      const photo = await apiFetch<Blob>("/api/v1/hrms/me/photo/", { binary: true });
      employee.profile_photo = URL.createObjectURL(photo);
    } catch {
      employee.profile_photo = null;
    }
  }
  return profile;
};

const portal = /^\/onboarding\/?$/.test(window.location.pathname);
const invitation = portal ? new URLSearchParams(location.hash.slice(1)).get("invite") : null;
if (portal && location.hash) history.replaceState(null, "", location.pathname);
const Portal = React.lazy(async () => ({ default: (await import("@platform/feature-hrms")).OnboardingPortal }));

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      {portal ? <React.Suspense fallback={<p>Loading My Onboarding…</p>}>
        <Portal invitation={invitation} />
      </React.Suspense> : <AuthProvider loadProfile={loadProfile}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </AuthProvider>}
    </QueryClientProvider>
  </React.StrictMode>,
);
