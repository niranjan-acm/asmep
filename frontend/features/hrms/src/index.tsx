import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import { useState, type ReactNode } from "react";

import { useAccess } from "./components/common";
import { Roles, Password } from "./pages/Access";
import { Approvals } from "./pages/Approvals";
import { EmployeeDetail, EmployeeForm, Employees } from "./pages/Employees";
import { MyAttendance } from "./pages/MyAttendance";
import { MyLeave } from "./pages/MyLeave";
import { MyPayslips } from "./pages/MyPayslips";
import { MyProfile } from "./pages/MyProfile";
import { Overview } from "./pages/Overview";
import { Payroll } from "./pages/Payroll";
import { Recruitment } from "./pages/Recruitment";
import { Settings } from "./pages/Settings";
import { TeamAttendance } from "./pages/TeamAttendance";

interface NavItem { to: string; label: string; end?: boolean }
interface NavGroup { title: string; items: NavItem[] }

function GroupIcon({ name }: { name: "work" | "people" | "admin" }) {
  const paths = {
    work: <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M8 2v4M16 2v4M3 9h18M8 13h3M13 13h3M8 16h3" /></>,
    people: <><circle cx="9" cy="8" r="3" /><circle cx="17" cy="9" r="2" /><path d="M3 20c.5-4 2.5-6 6-6s5.5 2 6 6M15 14c3 0 5 1.5 5.5 5" /></>,
    admin: <><circle cx="12" cy="12" r="3" /><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1" /></>,
  };
  return <svg className="hrms-nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

export default function HrmsApp() {
  const { isHr, isApprover, admin, can, payroll, directory, me } = useAccess();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    "My work": true,
    People: true,
    "HR admin": true,
  });

  const groups: NavGroup[] = [{
    title: "My work",
    items: [
      { to: "", label: "Overview", end: true },
      { to: "leave", label: "Leave" },
      { to: "attendance", label: "Attendance" },
      { to: "payslips", label: "Payslips" },
    ],
  }];

  const people: NavItem[] = [];
  if (isApprover) people.push({ to: "approvals", label: "Approvals" });
  if (can("attendance.approve") || ["manager", "department_head"].includes(me?.user.role ?? ""))
    people.push({ to: "team-attendance", label: "Team attendance" });
  if (directory) people.push({ to: "employees", label: "Employees" });
  else if (can("employee.create")) people.push({ to: "employees/new", label: "Add employee" });
  if (people.length) groups.push({ title: "People", items: people });

  const tools: NavItem[] = [];
  if (admin) tools.push({ to: "roles", label: "Roles & permissions" });
  if (payroll) tools.push({ to: "payroll", label: "Payroll" });
  if (can("recruitment.manage")) tools.push({ to: "recruitment", label: "Recruitment" });
  if (isHr) tools.push({ to: "settings", label: "Settings" });
  if (tools.length) groups.push({ title: "HR admin", items: tools });

  const currentPage = groups.flatMap((group) => group.items).find((item) =>
    item.to ? location.pathname.endsWith(`/${item.to}`) : location.pathname === "/hrms"
  )?.label ?? "Overview";

  const groupIcon = (title: string): "work" | "people" | "admin" =>
    title === "People" ? "people" : title === "HR admin" ? "admin" : "work";

  return (
    <div className={`hrms-module ${collapsed ? "is-collapsed" : ""}`}>
      <button type="button" className="hrms-mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open HRMS menu">
        <span aria-hidden="true">☰</span>
      </button>

      {mobileOpen && <button type="button" className="hrms-sidebar-backdrop" onClick={() => setMobileOpen(false)} aria-label="Close HRMS menu" />}

      <aside className={`hrms-sidebar ${mobileOpen ? "is-mobile-open" : ""}`} aria-label="HRMS navigation">
        <div className="hrms-sidebar-head">
          {!collapsed && <div><span>Navigation</span><strong>HRMS</strong></div>}
          <button
            type="button"
            className="hrms-collapse-button"
            onClick={() => setCollapsed((value) => !value)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? "›" : "‹"}
          </button>
        </div>

        <nav className="hrms-sidebar-nav">
          {groups.map((group) => {
            const open = !!openGroups[group.title];
            return (
              <section className="hrms-nav-group" key={group.title}>
                <button
                  type="button"
                  className="hrms-nav-parent"
                  aria-expanded={open}
                  title={collapsed ? group.title : undefined}
                  onClick={() => setOpenGroups((value) => ({ ...value, [group.title]: !value[group.title] }))}
                >
                  <GroupIcon name={groupIcon(group.title)} />
                  {!collapsed && <span>{group.title}</span>}
                  {!collapsed && <b aria-hidden="true">{open ? "⌃" : "⌄"}</b>}
                </button>

                {open && !collapsed && (
                  <div className="hrms-nav-children">
                    {group.items.map((item) => (
                      <NavLink
                        key={item.to || "overview"}
                        to={item.to}
                        end={item.end}
                        onClick={() => setMobileOpen(false)}
                      >
                        {item.label}
                      </NavLink>
                    ))}
                  </div>
                )}
              </section>
            );
          })}
        </nav>

        {!collapsed && <div className="hrms-sidebar-footer"><span>HRMS</span><small>Secure workspace</small></div>}
      </aside>

      <main className="hrms-content">
        <div className="hrms-breadcrumb" aria-label="Breadcrumb">
          <span>HRMS</span><b>/</b><strong>{currentPage}</strong>
        </div>
        <Routes>
          {admin && <Route path="roles" element={<Roles />} />}
          <Route path="password" element={<Password />} />
          <Route index element={<Overview />} />
          <Route path="leave" element={<MyLeave />} />
          <Route path="attendance" element={<MyAttendance />} />
          <Route path="payslips" element={<MyPayslips />} />
          <Route path="profile" element={<MyProfile />} />
          {isApprover && <Route path="approvals" element={<Approvals />} />}
          {(can("attendance.approve") || ["manager", "department_head"].includes(me?.user.role ?? "")) && <Route path="team-attendance" element={<TeamAttendance />} />}
          {directory && <Route path="employees" element={<Employees />} />}
          {can("employee.create") && <Route path="employees/new" element={<EmployeeForm />} />}
          {directory && <Route path="employees/:id" element={<EmployeeDetail />} />}
          {payroll && <Route path="payroll" element={<Payroll />} />}
          {can("recruitment.manage") && <Route path="recruitment" element={<Recruitment />} />}
          {isHr && <Route path="settings" element={<Settings />} />}
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
    </div>
  );
}
