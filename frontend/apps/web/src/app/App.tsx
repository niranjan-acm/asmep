import { useAuth } from "@platform/auth";
import { Badge, Button } from "@platform/ui";
import { Suspense, lazy } from "react";
import { Navigate, NavLink, Route, Routes } from "react-router-dom";

import { LoginPage } from "./LoginPage";

// Each business module is a separate lazy chunk: users download only what they open.
const Pmg = lazy(() => import("@platform/feature-pmg"));
const Hrms = lazy(() => import("@platform/feature-hrms"));
const Procurement = lazy(() => import("@platform/feature-procurement"));
const Disciplines = lazy(() => import("@platform/feature-disciplines"));

const ROLE_LABEL = { admin: "Admin", hr: "HR", manager: "Manager", employee: "Employee" } as const;

export function App() {
  const { status, me, signOut } = useAuth();
  if (status === "loading") return <div className="splash">Loading…</div>;
  if (status === "anon" || !me) return <LoginPage />;

  return (
    <div className="page-shell">
      <header className="topbar">
        <span className="brand">Company Platform</span>
        <nav className="modnav" aria-label="Modules">
          <NavLink to="/hrms">HRMS</NavLink>
          <NavLink to="/pmg">Projects</NavLink>
          <NavLink to="/disciplines">Engineering</NavLink>
          <NavLink to="/procurement">Procurement</NavLink>
        </nav>
        <div className="who">
          <small>{me.employee?.full_name ?? me.user.username}</small>
          <Badge tone="info">{ROLE_LABEL[me.user.role]}</Badge>
          <Button variant="ghost" small onClick={signOut}>Sign out</Button>
        </div>
      </header>
      <Suspense fallback={<div className="splash">Loading…</div>}>
        <Routes>
          <Route path="/" element={<Navigate to="/hrms" replace />} />
          <Route path="/hrms/*" element={<Hrms />} />
          <Route path="/pmg/*" element={<div className="main"><Pmg /></div>} />
          <Route path="/disciplines/*" element={<div className="main"><Disciplines /></div>} />
          <Route path="/procurement/*" element={<div className="main"><Procurement /></div>} />
          <Route path="*" element={<div className="main"><h1>Page not found</h1></div>} />
        </Routes>
      </Suspense>
    </div>
  );
}
