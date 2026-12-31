import { SuperAdmin } from "./pages/SuperAdmin";
import { Route, Routes } from "react-router-dom";

import { useAccess } from "./components/common";
import { OfferManagement } from "./components/OfferManagement";
import { Roles, Password } from "./pages/Access";
import { Approvals } from "./pages/Approvals";
import { EmployeeDirectory } from "./pages/EmployeeDirectory";
import { EmployeeWorkspace } from "./pages/EmployeeWorkspace";
import { EmployeeDetail, EmployeeForm } from "./pages/Employees";
import { MyAttendance } from "./pages/MyAttendance";
import { MyLeave } from "./pages/MyLeave";
import { MyPayslips } from "./pages/MyPayslips";
import { MyProfile } from "./pages/MyProfile";
import { Overview } from "./pages/Overview";
import { Payroll } from "./pages/Payroll";
import { VacancyManagement } from "./pages/VacancyManagement";
import { JobApplications } from "./pages/JobApplications";
import { CTCConfiguration } from "./pages/CTCConfiguration";
import { InterviewSchedule } from "./pages/InterviewSchedule";
import { MyInterviews } from "./pages/MyInterviews";
import { SelectedCandidates } from "./pages/SelectedCandidates";
import { PreOnboarding } from "./pages/PreOnboarding";
import { joiningMenus, OnboardingReview } from "./components/OnboardingReview";
import { Recruitment } from "./pages/Recruitment";
import { Settings } from "./pages/Settings";
import { TeamAttendance } from "./pages/TeamAttendance";

export { OnboardingPortal } from "./pages/OnboardingPortal";

export default function HrmsApp() {
  const { isHr, isApprover, admin, can, payroll, directory, me } = useAccess();
  return (
    <Routes>
      {admin && <Route path="super-admin" element={<SuperAdmin />} />}
      {admin && <Route path="roles" element={<Roles />} />}
      <Route
        path="password"
        element={
          <div className="password-page">
            <h1>Change Password</h1>
            <Password />
          </div>
        }
      />
      <Route index element={<Overview />} />
      <Route path="leave" element={<MyLeave />} />
      <Route path="attendance" element={<MyAttendance />} />
      <Route path="payslips" element={<MyPayslips />} />
      <Route path="profile/details" element={<EmployeeWorkspace />} />
      {directory && <Route path="employees/:id/access" element={<EmployeeDetail />} />}
      <Route path="profile" element={<MyProfile />} />
      {isApprover && <Route path="approvals" element={<Approvals />} />}
      {(can("attendance.approve") ||
        ["manager", "department_head"].includes(me?.user.role ?? "")) && (
        <Route path="team-attendance" element={<TeamAttendance />} />
      )}
      {directory && <Route path="employees" element={<EmployeeDirectory />} />}
      {can("employee.create") && <Route path="employees/new" element={<EmployeeForm />} />}
      {directory && (
        <Route path="employees/:id" element={isHr ? <EmployeeWorkspace /> : <EmployeeDetail />} />
      )}
      {payroll && <Route path="payroll" element={<Payroll />} />}
      <Route path="my-interviews" element={<MyInterviews />} />
      {joiningMenus.map(menu=>can(menu+".view") && <Route key={menu} path={menu} element={
        <OnboardingReview key={[menu,me?.user.id,me?.active_assignment_id].join("/")} menu={menu}/>
      }/>)}
      {can("onboarding.view") && <Route path="pre-onboarding" element={
        <PreOnboarding key={[me?.user.id, me?.active_assignment_id].join("/")} />
      } />}
      {can("offer.view") && <Route path="offers" element={
        <OfferManagement key={[me?.user.id, me?.active_assignment_id].join("/")} />
      } />}
      {can("ctc.view") && <Route path="ctc-configuration" element={
        <CTCConfiguration key={[me?.user.id, me?.active_assignment_id].join("/")} />
      } />}
      {can("ctc.calculate") && can("recruitment.manage") &&
        <Route path="ctc-calculation" element={<JobApplications selected calculation />} />}
      {can("recruitment.manage") && <>
        <Route path="job-applications" element={<JobApplications />} />
        <Route path="interviews" element={<InterviewSchedule />} />
        <Route path="selected-candidates" element={<SelectedCandidates />} />
      </>}
      <Route path="vacancies" element={<VacancyManagement />} />
      {can("recruitment.manage") && <Route path="recruitment" element={<Recruitment />} />}
      {isHr && <Route path="settings" element={<Settings />} />}
      <Route path="*" element={<h1>Page not found</h1>} />
    </Routes>
  );
}
