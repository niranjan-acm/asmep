import { useAuth } from "@platform/auth";
import { Suspense, lazy } from "react";
import { Route, Routes } from "react-router-dom";

import legacyStyles from "@platform/ui/src/styles.css?inline";
import { AppLayout } from "../components/AppLayout";
import { LoginPage } from "./LoginPage";

// Each business module is a separate lazy chunk: users download only what they open.
const MasterPage = lazy(() => import("./CompanyMaster"));
const Global = lazy(() => import("./Global"));
const Pmg = lazy(() => import("@platform/feature-pmg"));
const Hrms = lazy(() => import("@platform/feature-hrms"));
const Procurement = lazy(() => import("@platform/feature-procurement"));
const Disciplines = lazy(() => import("@platform/feature-disciplines"));

export function App() {
  const { status, me } = useAuth();
  if (status === "loading" || status === "anon" || !me) {
    return (
      <>
        <style>{legacyStyles}</style>
        {status === "loading" ? <div className="splash">Loading...</div> : <LoginPage />}
      </>
    );
  }
  return (
    <AppLayout key={me.active_assignment_id ?? me.user.id} me={me}>
      <Suspense fallback={<p role="status">Loading...</p>}>
        <Routes>
          <Route path="/global/:screen" element={<Global />} />
          <Route path="/hrms/companies" element={<MasterPage />} />
          <Route path="/hrms/masters/:resource" element={<MasterPage />} />
          <Route path="/hrms/*" element={<Hrms />} />
          <Route path="/pmg/*" element={<Pmg />} />
          <Route path="/disciplines/*" element={<Disciplines />} />
          <Route path="/procurement/*" element={<Procurement />} />
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </Suspense>
    </AppLayout>
  );
}
