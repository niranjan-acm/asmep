import { NavLink, Route, Routes } from "react-router-dom";

import { useAccess } from "./components/common";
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

export default function HrmsApp() {
  const { isHr, isApprover } = useAccess();
  const groups: { title: string; items: NavItem[] }[] = [
    { title: "My work", items: [
      { to: "", label: "Overview", end: true }, { to: "leave", label: "Leave" }, { to: "attendance", label: "Attendance" },
      { to: "payslips", label: "Payslips" }, { to: "profile", label: "Profile" },
    ] },
  ];
  if (isApprover) groups.push({ title: isHr ? "People" : "My team", items: [
    { to: "approvals", label: "Approvals" }, { to: "team-attendance", label: "Team attendance" }, { to: "employees", label: "Employees" },
  ] });
  if (isHr) groups.push({ title: "HR admin", items: [
    { to: "payroll", label: "Payroll" }, { to: "recruitment", label: "Recruitment" }, { to: "settings", label: "Settings" },
  ] });

  return (
    <div className="module">
      <aside className="subnav" aria-label="HRMS sections">
        {groups.map((g) => (
          <div key={g.title}>
            <h3>{g.title}</h3>
            {g.items.map((i) => <NavLink key={i.to} to={i.to} end={i.end}>{i.label}</NavLink>)}
          </div>
        ))}
      </aside>
      <main className="main">
        <Routes>
          <Route index element={<Overview />} />
          <Route path="leave" element={<MyLeave />} />
          <Route path="attendance" element={<MyAttendance />} />
          <Route path="payslips" element={<MyPayslips />} />
          <Route path="profile" element={<MyProfile />} />
          <Route path="approvals" element={<Approvals />} />
          <Route path="team-attendance" element={<TeamAttendance />} />
          <Route path="employees" element={<Employees />} />
          <Route path="employees/new" element={<EmployeeForm />} />
          <Route path="employees/:id" element={<EmployeeDetail />} />
          <Route path="payroll" element={<Payroll />} />
          <Route path="recruitment" element={<Recruitment />} />
          <Route path="settings" element={<Settings />} />
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
    </div>
  );
}
