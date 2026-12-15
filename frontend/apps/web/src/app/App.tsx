import { API_BASE, roleLabels as ROLE_LABEL, useAuth } from "@platform/auth";
import { Suspense, lazy, useEffect, useRef, useState } from "react";
import { Navigate, NavLink, Route, Routes, useLocation } from "react-router-dom";

import { LoginPage } from "./LoginPage";

// Each business module is a separate lazy chunk: users download only what they open.
const Pmg = lazy(() => import("@platform/feature-pmg"));
const Hrms = lazy(() => import("@platform/feature-hrms"));
const Procurement = lazy(() => import("@platform/feature-procurement"));
const Disciplines = lazy(() => import("@platform/feature-disciplines"));

function initials(name: string) {
  return name.split(/\s+/).filter(Boolean).slice(0, 2)
    .map((part) => part[0]?.toUpperCase()).join("") || "U";
}

function ProfileAvatar({ name, photo, large = false }: { name: string; photo?: string | null; large?: boolean }) {
  const src = photo ? (photo.startsWith("http") ? photo : `${API_BASE}${photo}`) : null;
  return (
    <span className={`hrms-avatar ${large ? "hrms-avatar-large" : ""}`}>
      <span className="hrms-avatar-fallback">{initials(name)}</span>
      {src && <img src={src} alt="" onError={(event) => { event.currentTarget.style.display = "none"; }} />}
    </span>
  );
}

export function App() {
  const { status, me, signOut } = useAuth();
  const location = useLocation();
  const [profileOpen, setProfileOpen] = useState(false);
  const [modulesOpen, setModulesOpen] = useState(false);
  const profileRef = useRef<HTMLDivElement>(null);
  const modulesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const closeMenus = (event: MouseEvent) => {
      if (!profileRef.current?.contains(event.target as Node)) setProfileOpen(false);
      if (!modulesRef.current?.contains(event.target as Node)) setModulesOpen(false);
    };
    document.addEventListener("mousedown", closeMenus);
    return () => document.removeEventListener("mousedown", closeMenus);
  }, []);

  if (status === "loading") return <div className="splash">Loading…</div>;
  if (status === "anon" || !me) return <LoginPage />;

  const displayName = me.employee?.full_name ?? me.user.username;
  const activeModuleLabel = location.pathname.startsWith("/pmg/")
    ? "Projects"
    : location.pathname.startsWith("/disciplines/")
      ? "Engineering"
      : location.pathname.startsWith("/procurement")
        ? "Procurement"
        : location.pathname.startsWith("/hrms")
          ? "Human Resources"
          : "";

  return (
    <div className="page-shell">
      <header className="hrms-topbar">
        <div className="hrms-brand">
          <span className="hrms-brand-mark" aria-hidden="true">A</span>
          <div>
            <strong>ASMEP</strong>
            <small>{activeModuleLabel}</small>
          </div>
        </div>

        <div className="module-launcher" ref={modulesRef}>
          <button
            type="button"
            className="module-launcher-trigger"
            aria-label="Open modules"
            aria-haspopup="menu"
            aria-expanded={modulesOpen}
            onClick={() => { setModulesOpen((open) => !open); setProfileOpen(false); }}
          >
            <span aria-hidden="true">▦</span>
            <span>Modules</span>
          </button>
          {modulesOpen && (
            <div className="module-launcher-menu" role="menu">
              <NavLink to="/hrms" onClick={() => setModulesOpen(false)}>
                <span className="module-tile-icon" aria-hidden="true">⌂</span><strong>HRMS</strong>
              </NavLink>
              <NavLink to="/pmg" onClick={() => setModulesOpen(false)}>
                <span className="module-tile-icon" aria-hidden="true">▦</span><strong>Projects</strong>
              </NavLink>
              <NavLink to="/disciplines" onClick={() => setModulesOpen(false)}>
                <span className="module-tile-icon" aria-hidden="true">◇</span><strong>Engineering</strong>
              </NavLink>
              <NavLink to="/procurement" onClick={() => setModulesOpen(false)}>
                <span className="module-tile-icon" aria-hidden="true">▱</span><strong>Procurement</strong>
              </NavLink>
            </div>
          )}
        </div>

        <div className="hrms-profile" ref={profileRef}>
          <button
            type="button"
            className="hrms-profile-trigger"
            aria-haspopup="menu"
            aria-expanded={profileOpen}
            onClick={() => { setProfileOpen((open) => !open); setModulesOpen(false); }}
          >
            <ProfileAvatar name={displayName} photo={me.employee?.profile_photo} />
            <span className="hrms-profile-copy">
              <strong>{displayName}</strong>
              <small>{ROLE_LABEL[me.user.role]}</small>
            </span>
            <span className="hrms-profile-chevron" aria-hidden="true">⌄</span>
          </button>
          {profileOpen && (
            <div className="hrms-profile-menu" role="menu">
              <div className="hrms-profile-summary">
                <ProfileAvatar name={displayName} photo={me.employee?.profile_photo} large />
                <div><strong>{displayName}</strong><small>{me.employee?.work_email ?? me.user.username}</small></div>
              </div>
              <NavLink to="/hrms/profile" role="menuitem" onClick={() => setProfileOpen(false)}>My profile</NavLink>
              <NavLink to="/hrms/password" role="menuitem" onClick={() => setProfileOpen(false)}>Change password</NavLink>
              <button type="button" className="hrms-signout" onClick={signOut}>Sign out</button>
            </div>
          )}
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
