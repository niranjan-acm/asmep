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
import { AttendanceDashboard } from "./pages/AttendanceDashboard";
import { MobilePunch } from "./pages/MobilePunch";
import { AttendanceRegularization } from "./pages/AttendanceRegularization";
import { AttendanceApprovals } from "./pages/AttendanceApprovals";
import { LateComing } from "./pages/LateComing";
import { MissingPunch } from "./pages/MissingPunch";
import { OvertimeManagement } from "./pages/OvertimeManagement";
import { BiometricDevices } from "./pages/BiometricDevices";
import { MyLeave } from "./pages/MyLeave";
import { LeaveDashboard } from "./pages/LeaveDashboard";
import { LeaveApplication } from "./pages/LeaveApplication";
import { LeaveBalance } from "./pages/LeaveBalance";
import { LeaveHistory } from "./pages/LeaveHistory";
import { LeaveCalendar } from "./pages/LeaveCalendar";
import { TeamLeave } from "./pages/TeamLeave";
import { LeaveApprovals } from "./pages/LeaveApprovals";
import { LeaveCancellation } from "./pages/LeaveCancellation";
import { LeaveTypeMaster } from "./pages/LeaveTypeMaster";
import { LeavePolicy } from "./pages/LeavePolicy";
import { LeaveAllocation } from "./pages/LeaveAllocation";
import { LeaveAdjustment } from "./pages/LeaveAdjustment";
import { LeaveLedger } from "./pages/LeaveLedger";
import { CompensatoryOff } from "./pages/CompensatoryOff";
import { LeaveEncashment } from "./pages/LeaveEncashment";
import { HolidayCalendar } from "./pages/HolidayCalendar";
import { ELDeductions } from "./pages/ELDeductions";
import { LOP } from "./pages/LOP";
import { LeaveYearClosing } from "./pages/LeaveYearClosing";
import { LeaveReports } from "./pages/LeaveReports";
import { MyPayslips } from "./pages/MyPayslips";
import { MyProfile } from "./pages/MyProfile";
import { Overview } from "./pages/Overview";
import { SalaryComponentMaster } from "./pages/SalaryComponentMaster";
import { SalaryStructureTemplate } from "./pages/SalaryStructureTemplate";
import { PolicyCategoryMaster } from "./pages/PolicyCategoryMaster";
import { PolicyTypeMaster } from "./pages/PolicyTypeMaster";
import { ComplianceCategoryMaster } from "./pages/ComplianceCategoryMaster";
import { ComplianceTypeMaster } from "./pages/ComplianceTypeMaster";
import { ComplianceFrequencyMaster } from "./pages/ComplianceFrequencyMaster";
import { StatutoryFormMaster } from "./pages/StatutoryFormMaster";
import { GrievanceCategoryMaster } from "./pages/GrievanceCategoryMaster";
import { DisciplinaryActionMaster } from "./pages/DisciplinaryActionMaster";
import { CommitteeMaster } from "./pages/CommitteeMaster";
import { NoticeTemplateMaster } from "./pages/NoticeTemplateMaster";
import { EngagementCategoryMaster } from "./pages/EngagementCategoryMaster";
import { EngagementEventTypeMaster } from "./pages/EngagementEventTypeMaster";
import { EngagementExpenseCategoryMaster } from "./pages/EngagementExpenseCategoryMaster";
import { EngagementRewardMaster } from "./pages/EngagementRewardMaster";
import { EngagementPolicy } from "./pages/EngagementPolicy";
import { EngagementDashboard } from "./pages/EngagementDashboard";
import { AnnualBudgets } from "./pages/AnnualBudgets";
import { MonthlyBudgetAllocation } from "./pages/MonthlyBudgetAllocation";
import { EngagementBudgetApproval } from "./pages/EngagementBudgetApproval";
import { EngagementBudgetRevision } from "./pages/EngagementBudgetRevision";
import { EngagementEvents } from "./pages/EngagementEvents";
import { EngagementCalendar } from "./pages/EngagementCalendar";
import { FestivalPlanning } from "./pages/FestivalPlanning";
import { EventRegistration } from "./pages/EventRegistration";
import { EventAttendance } from "./pages/EventAttendance";
import { EventFeedback } from "./pages/EventFeedback";
import { EngagementExpenses } from "./pages/EngagementExpenses";
import { EngagementExpenseApproval } from "./pages/EngagementExpenseApproval";
import { BudgetVsActual } from "./pages/BudgetVsActual";
import { EngagementAnnouncements } from "./pages/EngagementAnnouncements";
import { BirthdaysAnniversaries } from "./pages/BirthdaysAnniversaries";
import { RewardsRecognition } from "./pages/RewardsRecognition";
import { EmployeeAppreciation } from "./pages/EmployeeAppreciation";
import { SurveysPolls } from "./pages/SurveysPolls";
import { SuggestionBox } from "./pages/SuggestionBox";
import { EmployeeWelfare } from "./pages/EmployeeWelfare";
import { EngagementReports } from "./pages/EngagementReports";
import { SeparationTypeMaster } from "./pages/SeparationTypeMaster";
import { SeparationReasonMaster } from "./pages/SeparationReasonMaster";
import { NoticePeriodPolicy } from "./pages/NoticePeriodPolicy";
import { ExitChecklistMaster } from "./pages/ExitChecklistMaster";
import { ClearanceDepartmentMaster } from "./pages/ClearanceDepartmentMaster";
import { ExitInterviewQuestionnaire } from "./pages/ExitInterviewQuestionnaire";
import { FinalSettlementPolicy } from "./pages/FinalSettlementPolicy";
import { GratuityConfiguration } from "./pages/GratuityConfiguration";
import { ExitDocumentTemplate } from "./pages/ExitDocumentTemplate";
import { ExitDashboard } from "./pages/ExitDashboard";
import { Resignation } from "./pages/Resignation";
import { ResignationApproval } from "./pages/ResignationApproval";
import { ResignationWithdrawal } from "./pages/ResignationWithdrawal";
import { NoticePeriod } from "./pages/NoticePeriod";
import { NoticePeriodWaiver } from "./pages/NoticePeriodWaiver";
import { Termination } from "./pages/Termination";
import { Retirement } from "./pages/Retirement";
import { Absconding } from "./pages/Absconding";
import { ContractExpiry } from "./pages/ContractExpiry";
import { ExitChecklist } from "./pages/ExitChecklist";
import { ExitHandover } from "./pages/ExitHandover";
import { KnowledgeTransfer } from "./pages/KnowledgeTransfer";
import { ProjectHandover } from "./pages/ProjectHandover";
import { ExitClearance } from "./pages/ExitClearance";
import { AssetClearance } from "./pages/AssetClearance";
import { FinanceClearance } from "./pages/FinanceClearance";
import { ExitInterview } from "./pages/ExitInterview";
import { NoDuesCertificate } from "./pages/NoDuesCertificate";
import { FinalSettlement } from "./pages/FinalSettlement";
import { PendingSalary } from "./pages/PendingSalary";
import { ExitLeaveEncashment } from "./pages/ExitLeaveEncashment";
import { GratuityCalculation } from "./pages/GratuityCalculation";
import { NoticePayRecovery } from "./pages/NoticePayRecovery";
import { ExitLoanRecovery } from "./pages/ExitLoanRecovery";
import { SettlementApproval } from "./pages/SettlementApproval";
import { SettlementPayment } from "./pages/SettlementPayment";
import { RelievingLetter } from "./pages/RelievingLetter";
import { ExperienceCertificate } from "./pages/ExperienceCertificate";
import { SettlementStatement } from "./pages/SettlementStatement";
import { EmployeeAccountClosure } from "./pages/EmployeeAccountClosure";
import { ExitHistory } from "./pages/ExitHistory";
import { ExitReports } from "./pages/ExitReports";
import { ComplianceDashboard } from "./pages/ComplianceDashboard";
import { CompanyPolicies } from "./pages/CompanyPolicies";
import { PolicyVersions } from "./pages/PolicyVersions";
import { PolicyDocuments } from "./pages/PolicyDocuments";
import { PolicyApproval } from "./pages/PolicyApproval";
import { PolicyPublishing } from "./pages/PolicyPublishing";
import { PolicyAssignment } from "./pages/PolicyAssignment";
import { Acknowledgements } from "./pages/Acknowledgements";
import { MyPolicies } from "./pages/MyPolicies";
import { ComplianceCalendar } from "./pages/ComplianceCalendar";
import { ComplianceRegister } from "./pages/ComplianceRegister";
import { StatutoryForms } from "./pages/StatutoryForms";
import { ComplianceSubmission } from "./pages/ComplianceSubmission";
import { ComplianceRenewal } from "./pages/ComplianceRenewal";
import { EmployeeGrievance } from "./pages/EmployeeGrievance";
import { GrievanceResolution } from "./pages/GrievanceResolution";
import { DisciplinaryAction } from "./pages/DisciplinaryAction";
import { ShowCauseNotice } from "./pages/ShowCauseNotice";
import { WarningLetters } from "./pages/WarningLetters";
import { CommitteeManagement } from "./pages/CommitteeManagement";
import { ConfidentialPoshWorkflow } from "./pages/ConfidentialPoshWorkflow";
import { ComplianceReports } from "./pages/ComplianceReports";
import { PayrollPolicy } from "./pages/PayrollPolicy";
import { PayrollCalendar } from "./pages/PayrollCalendar";
import { StatutoryConfiguration } from "./pages/StatutoryConfiguration";
import { TaxConfiguration } from "./pages/TaxConfiguration";
import { OvertimeRateMaster } from "./pages/OvertimeRateMaster";
import { DeductionRules } from "./pages/DeductionRules";
import { LoanAdvanceType } from "./pages/LoanAdvanceType";
import { ReimbursementCategory } from "./pages/ReimbursementCategory";
import { BonusIncentiveType } from "./pages/BonusIncentiveType";
import { BankPaymentConfiguration } from "./pages/BankPaymentConfiguration";
import { PayrollDashboard } from "./pages/PayrollDashboard";
import { EmployeeSalary } from "./pages/EmployeeSalary";
import { SalaryRevisions } from "./pages/SalaryRevisions";
import { PayrollPeriod } from "./pages/PayrollPeriod";
import { PayrollAttendance } from "./pages/PayrollAttendance";
import { PayrollLeave } from "./pages/PayrollLeave";
import { PayrollOvertime } from "./pages/PayrollOvertime";
import { VariableEarnings } from "./pages/VariableEarnings";
import { BonusIncentives } from "./pages/BonusIncentives";
import { LoansAdvances } from "./pages/LoansAdvances";
import { Reimbursement } from "./pages/Reimbursement";
import { OtherDeductions } from "./pages/OtherDeductions";
import { PayrollEncashment } from "./pages/PayrollEncashment";
import { PayrollArrears } from "./pages/PayrollArrears";
import { PayrollVerification } from "./pages/PayrollVerification";
import { PayrollApprovals } from "./pages/PayrollApprovals";
import { StatutoryDeductions } from "./pages/StatutoryDeductions";
import { BankPayment } from "./pages/BankPayment";
import { PaymentReconciliation } from "./pages/PaymentReconciliation";
import { PayrollClosing } from "./pages/PayrollClosing";
import { PayrollReports } from "./pages/PayrollReports";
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
import { Settings, Shifts } from "./pages/Settings";
import { TeamAttendance } from "./pages/TeamAttendance";

export { OnboardingPortal } from "./pages/OnboardingPortal";

export default function HrmsApp() {
  const { isHr, isApprover, admin, can, payroll, directory, me } = useAccess();
  return (
    <Routes>
      <Route path="engagement-category-master" element={<EngagementCategoryMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="event-type-master" element={<EngagementEventTypeMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="expense-category-master" element={<EngagementExpenseCategoryMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="reward-recognition-master" element={<EngagementRewardMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="engagement-policy" element={<EngagementPolicy key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="engagement-dashboard" element={<EngagementDashboard key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="annual-budgets" element={<AnnualBudgets key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="monthly-budget-allocation" element={<MonthlyBudgetAllocation key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="budget-approval" element={<EngagementBudgetApproval key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="budget-revision" element={<EngagementBudgetRevision key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="events" element={<EngagementEvents key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="engagement-calendar" element={<EngagementCalendar key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="festival-planning" element={<FestivalPlanning key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="event-registration" element={<EventRegistration key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="event-attendance" element={<EventAttendance key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="event-feedback" element={<EventFeedback key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="expenses" element={<EngagementExpenses key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="expense-approval" element={<EngagementExpenseApproval key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="budget-vs-actual" element={<BudgetVsActual key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="announcements-circulars" element={<EngagementAnnouncements key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="birthdays-work-anniversaries" element={<BirthdaysAnniversaries key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="rewards-recognition" element={<RewardsRecognition key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="employee-appreciation" element={<EmployeeAppreciation key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="surveys-polls" element={<SurveysPolls key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="suggestion-box" element={<SuggestionBox key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="employee-welfare" element={<EmployeeWelfare key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="engagement-reports" element={<EngagementReports key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="separation-type-master" element={<SeparationTypeMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="separation-reason-master" element={<SeparationReasonMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="notice-period-policy" element={<NoticePeriodPolicy key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-checklist-master" element={<ExitChecklistMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="clearance-department-master" element={<ClearanceDepartmentMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-interview-questionnaire" element={<ExitInterviewQuestionnaire key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="ff-settlement-policy" element={<FinalSettlementPolicy key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="gratuity-configuration" element={<GratuityConfiguration key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-document-template" element={<ExitDocumentTemplate key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-dashboard" element={<ExitDashboard key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="resignation" element={<Resignation key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="resignation-approval" element={<ResignationApproval key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="resignation-withdrawal" element={<ResignationWithdrawal key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="notice-period" element={<NoticePeriod key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="notice-period-waiver" element={<NoticePeriodWaiver key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="termination" element={<Termination key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="retirement" element={<Retirement key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="absconding" element={<Absconding key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="contract-expiry" element={<ContractExpiry key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-checklist" element={<ExitChecklist key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="handover" element={<ExitHandover key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="knowledge-transfer" element={<KnowledgeTransfer key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="project-handover" element={<ProjectHandover key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="clearance" element={<ExitClearance key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="it-asset-clearance" element={<AssetClearance key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="finance-clearance" element={<FinanceClearance key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-interview" element={<ExitInterview key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="no-dues-certificate" element={<NoDuesCertificate key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="final-settlement" element={<FinalSettlement key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="pending-salary" element={<PendingSalary key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-leave-encashment" element={<ExitLeaveEncashment key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="gratuity-calculation" element={<GratuityCalculation key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="notice-pay-recovery" element={<NoticePayRecovery key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="loan-advance-recovery" element={<ExitLoanRecovery key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="settlement-approval" element={<SettlementApproval key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="settlement-payment" element={<SettlementPayment key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="relieving-letter" element={<RelievingLetter key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="experience-certificate" element={<ExperienceCertificate key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="settlement-statement" element={<SettlementStatement key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="employee-account-closure" element={<EmployeeAccountClosure key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-history" element={<ExitHistory key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="exit-reports" element={<ExitReports key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="policy-category-master" element={<PolicyCategoryMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="policy-type-master" element={<PolicyTypeMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-category-master" element={<ComplianceCategoryMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-type-master" element={<ComplianceTypeMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-frequency-master" element={<ComplianceFrequencyMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="statutory-form-master" element={<StatutoryFormMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="grievance-category-master" element={<GrievanceCategoryMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="disciplinary-action-master" element={<DisciplinaryActionMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="committee-master" element={<CommitteeMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="notice-template-master" element={<NoticeTemplateMaster key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-dashboard" element={<ComplianceDashboard key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="company-policies" element={<CompanyPolicies key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="policy-versions" element={<PolicyVersions key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="policy-documents" element={<PolicyDocuments key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="policy-approval" element={<PolicyApproval key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="policy-publishing" element={<PolicyPublishing key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="policy-assignment" element={<PolicyAssignment key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="acknowledgements" element={<Acknowledgements key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="my-policies" element={<MyPolicies key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-calendar" element={<ComplianceCalendar key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-register" element={<ComplianceRegister key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="statutory-forms" element={<StatutoryForms key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-submission" element={<ComplianceSubmission key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-renewal" element={<ComplianceRenewal key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="employee-grievance" element={<EmployeeGrievance key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="grievance-resolution" element={<GrievanceResolution key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="disciplinary-action" element={<DisciplinaryAction key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="show-cause-notice" element={<ShowCauseNotice key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="warning-letters" element={<WarningLetters key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="committee-management" element={<CommitteeManagement key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="confidential-posh-workflow" element={<ConfidentialPoshWorkflow key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
      <Route path="compliance-reports" element={<ComplianceReports key={[me?.user.id, me?.active_assignment_id].join("/")} />} />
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
      {isHr && <Route path="leave-dashboard" element={<LeaveDashboard key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      <Route path="leave-application" element={<LeaveApplication key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      <Route path="leave-balance" element={<LeaveBalance key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      <Route path="leave-history" element={<LeaveHistory key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      <Route path="leave-calendar" element={<LeaveCalendar key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      {(can("leave.approve") || ["manager", "department_head"].includes(me?.user.role ?? "")) && <Route path="team-leave" element={<TeamLeave key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      {(can("leave.approve") || ["manager", "department_head"].includes(me?.user.role ?? "")) && <Route path="leave-approvals" element={<LeaveApprovals key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      <Route path="leave-cancellation" element={<LeaveCancellation key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      {isHr && <Route path="leave-type-master" element={<LeaveTypeMaster key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      {isHr && <Route path="leave-policy" element={<LeavePolicy key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      {isHr && <Route path="leave-allocation" element={<LeaveAllocation key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      {isHr && <Route path="leave-adjustment" element={<LeaveAdjustment key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      <Route path="leave-ledger" element={<LeaveLedger key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      <Route path="compensatory-off" element={<CompensatoryOff key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      <Route path="leave-encashment" element={<LeaveEncashment key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      {isHr && <Route path="holiday-calendar" element={<HolidayCalendar key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      {isHr && <Route path="el-deductions" element={<ELDeductions key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      {isHr && <Route path="lop" element={<LOP key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      {isHr && <Route path="leave-year-closing" element={<LeaveYearClosing key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>}
      <Route path="leave-reports" element={<LeaveReports key={[me?.user.id,me?.active_assignment_id].join("/")}/>}/>
      <Route path="attendance" element={<MyAttendance />} />
      <Route path="mobile-punch" element={<MobilePunch/>}/>
      <Route path="regularization" element={<AttendanceRegularization/>}/>
      {(can("attendance.approve") || ["manager","department_head"].includes(me?.user.role ?? "")) &&
        <Route path="regularization-approval" element={<AttendanceApprovals/>}/>}
      <Route path="late-coming" element={<LateComing/>}/>
      <Route path="missing-punch" element={<MissingPunch/>}/>
      <Route path="overtime-management" element={<OvertimeManagement/>}/>
      <Route path="attendance-reports" element={<AttendanceDashboard section="Attendance Reports"/>}/>
      {isHr && <Route path="biometric-devices" element={<BiometricDevices key={me?.active_assignment_id}/>}/>}
      {isHr && ([
        ["attendance-management", "Attendance Dashboard"],
        ["attendance-register", "Attendance Register"],
        ["attendance-policy", "Attendance Policy"],
        ["manual-attendance", "Manual Attendance"],
        ["attendance-import", "Attendance Import"],
        ["monthly-finalization", "Monthly Finalization"],
      ] as const).map(([path, section])=><Route key={path} path={path} element={
        <AttendanceDashboard key={[path,me?.user.id,me?.active_assignment_id].join("/")} section={section}/>
      }/>)}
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
      {payroll && <Route path="salary-component-master" element={<SalaryComponentMaster key={me?.active_assignment_id} />} />}
      {payroll && <Route path="salary-structure-template" element={<SalaryStructureTemplate key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-policy" element={<PayrollPolicy key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-calendar" element={<PayrollCalendar key={me?.active_assignment_id} />} />}
      {payroll && <Route path="statutory-configuration" element={<StatutoryConfiguration key={me?.active_assignment_id} />} />}
      {payroll && <Route path="tax-configuration" element={<TaxConfiguration key={me?.active_assignment_id} />} />}
      {payroll && <Route path="overtime-rate-master" element={<OvertimeRateMaster key={me?.active_assignment_id} />} />}
      {payroll && <Route path="deduction-rules" element={<DeductionRules key={me?.active_assignment_id} />} />}
      {payroll && <Route path="loan-advance-type" element={<LoanAdvanceType key={me?.active_assignment_id} />} />}
      {payroll && <Route path="reimbursement-category" element={<ReimbursementCategory key={me?.active_assignment_id} />} />}
      {payroll && <Route path="bonus-incentive-type" element={<BonusIncentiveType key={me?.active_assignment_id} />} />}
      {payroll && <Route path="bank-payment-configuration" element={<BankPaymentConfiguration key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-dashboard" element={<PayrollDashboard key={me?.active_assignment_id} />} />}
      {payroll && <Route path="employee-salary" element={<EmployeeSalary key={me?.active_assignment_id} />} />}
      {payroll && <Route path="salary-revisions" element={<SalaryRevisions key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-period" element={<PayrollPeriod key={me?.active_assignment_id} />} />}
      {payroll && <Route path="attendance-summary" element={<PayrollAttendance key={me?.active_assignment_id} />} />}
      {payroll && <Route path="leave-lop" element={<PayrollLeave key={me?.active_assignment_id} />} />}
      {payroll && <Route path="overtime" element={<PayrollOvertime key={me?.active_assignment_id} />} />}
      {payroll && <Route path="variable-earnings" element={<VariableEarnings key={me?.active_assignment_id} />} />}
      {payroll && <Route path="bonus-incentives" element={<BonusIncentives key={me?.active_assignment_id} />} />}
      {payroll && <Route path="loans-advances" element={<LoansAdvances key={me?.active_assignment_id} />} />}
      {payroll && <Route path="reimbursement" element={<Reimbursement key={me?.active_assignment_id} />} />}
      {payroll && <Route path="other-deductions" element={<OtherDeductions key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-encashment" element={<PayrollEncashment key={me?.active_assignment_id} />} />}
      {payroll && <Route path="arrears" element={<PayrollArrears key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-verification" element={<PayrollVerification key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-approval" element={<PayrollApprovals key={me?.active_assignment_id} />} />}
      {payroll && <Route path="statutory-deductions" element={<StatutoryDeductions key={me?.active_assignment_id} />} />}
      {payroll && <Route path="bank-payment" element={<BankPayment key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payment-reconciliation" element={<PaymentReconciliation key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-closing" element={<PayrollClosing key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll-reports" element={<PayrollReports key={me?.active_assignment_id} />} />}
      {payroll && <Route path="payroll" element={<Payroll key={me?.active_assignment_id} />} />}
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
      {isHr && <Route path="shifts" element={<Shifts key={me?.active_assignment_id} />} />}
      {isHr && <Route path="settings" element={<Settings />} />}
      <Route path="*" element={<h1>Page not found</h1>} />
    </Routes>
  );
}
