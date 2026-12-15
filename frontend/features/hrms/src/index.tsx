import { NavLink, Route, Routes } from "react-router-dom";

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

export default function HrmsApp() {
  const { isHr, isApprover, admin, can, payroll, directory, me } = useAccess();
  const groups: { title: string; items: NavItem[] }[] = [
    { title: "My work", items: [
      { to: "", label: "Overview", end: true }, { to: "leave", label: "Leave" }, { to: "attendance", label: "Attendance" },
      { to: "payslips", label: "Payslips" }, { to: "profile", label: "Profile" }, { to: "password", label: "Password" },
    ] },
  ];
  const people: NavItem[] = [];
  if (isApprover) people.push({ to: "approvals", label: "Approvals" });
  if (can("attendance.approve") || ["manager","department_head"].includes(me?.user.role ?? ""))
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
          {admin && <Route path="roles" element={<Roles />} />}
          <Route path="password" element={<Password />} />
          <Route index element={<Overview />} />
          <Route path="leave" element={<MyLeave />} />
          <Route path="attendance" element={<MyAttendance />} />
          <Route path="payslips" element={<MyPayslips />} />
          <Route path="profile" element={<MyProfile />} />
          {(isApprover) && <Route path="approvals" element={<Approvals />} />}
          {(can("attendance.approve") || ["manager", "department_head"].includes(me?.user.role ?? "")) && <Route path="team-attendance" element={<TeamAttendance />} />}
          {(directory) && <Route path="employees" element={<Employees />} />}
          {(can("employee.create")) && <Route path="employees/new" element={<EmployeeForm />} />}
          {(directory) && <Route path="employees/:id" element={<EmployeeDetail />} />}
          {(payroll) && <Route path="payroll" element={<Payroll />} />}
          {(can("recruitment.manage")) && <Route path="recruitment" element={<Recruitment />} />}
          {(isHr) && <Route path="settings" element={<Settings />} />}
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
    </div>
  );
}
