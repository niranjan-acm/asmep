from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import access, attendance, candidate, core, ctc, employee, interview, leave, offer, payroll, recruitment
from .views.attendance_management import AttendanceManagementView
from .views.compliance import ComplianceView
from .views.engagement import EngagementView
from .views.exit_management import ExitManagementView
from .views.leave_management import LeaveManagementView
from .views.onboarding_portal import PortalViewSet
from .views.onboarding_review import JoiningViewSet
from .views.payroll_management import PayrollManagementView
from .views.pre_onboarding import PreOnboardingViewSet
from .views.workspace import EmployeeWorkspaceView

router = DefaultRouter()
router.register("onboarding-portal", PortalViewSet, "onboarding-portal")
router.register("onboarding-cases", PreOnboardingViewSet, "onboarding-case")
router.register("offers", offer.OfferViewSet, "offer")
router.register("ctc-configurations", ctc.CTCConfigurationViewSet, "ctc-configuration")
router.register("ctc-proposals", ctc.CTCProposalViewSet, "ctc-proposal")
# core
router.register("branches", core.BranchViewSet, "branches")
router.register("grades", core.GradeViewSet, "grades")
router.register("employment-types", core.EmploymentTypeViewSet, "employment-types")
router.register("employee-statuses", core.EmployeeStatusViewSet, "employee-statuses")
router.register("document-types", core.DocumentTypeViewSet, "document-types")
router.register("relationships", core.RelationshipViewSet, "relationships")
router.register("qualifications", core.QualificationViewSet, "qualifications")
router.register("recruitment-sources", core.RecruitmentSourceViewSet, "recruitment-sources")
router.register("interview-types", core.InterviewTypeViewSet, "interview-types")
router.register("skills", core.SkillViewSet, "skills")
router.register("companies", core.CompanyViewSet, "company")
router.register("departments", core.DepartmentViewSet, "department")
router.register("designations", core.DesignationViewSet, "designation")
router.register("locations", core.LocationViewSet, "location")
router.register("shifts", core.ShiftViewSet, "shift")
# employees
router.register("employees", employee.EmployeeViewSet, "employee")
router.register("documents", employee.EmployeeDocumentViewSet, "document")
router.register("bank-details", employee.BankDetailViewSet, "bank-detail")
# attendance & leave
router.register("attendance", attendance.AttendanceViewSet, "attendance")
router.register("attendance-regularizations", attendance.RegularizationViewSet, "regularization")
router.register("biometric-devices", attendance.BiometricDeviceViewSet, "biometric-device")
router.register("leave-types", leave.LeaveTypeViewSet, "leave-type")
router.register("leave-balances", leave.LeaveBalanceViewSet, "leave-balance")
router.register("leave-requests", leave.LeaveRequestViewSet, "leave-request")
router.register("holidays", leave.HolidayViewSet, "holiday")
# payroll
router.register("salary-structures", payroll.SalaryStructureViewSet, "salary-structure")
router.register("payslips", payroll.PayslipViewSet, "payslip")
# recruitment
router.register("job-applications", interview.JobApplicationViewSet, "job-application")
router.register("selected-candidates", interview.SelectedCandidateViewSet, "selected-candidate")
router.register("interviews", interview.InterviewViewSet, "interview")
router.register("my-interviews", interview.MyInterviewViewSet, "my-interview")
router.register("jobs", recruitment.JobPostingViewSet, "job")
router.register("candidates", candidate.CandidateViewSet, "candidate")
router.register("applicants", recruitment.ApplicantViewSet, "applicant")

urlpatterns = [
    path("exit-masters/", ExitManagementView.as_view(resource="exit-masters")),
    path("exit-dashboard/", ExitManagementView.as_view(resource="exit-dashboard")),
    path("exit-resignations/", ExitManagementView.as_view(resource="exit-resignations")),
    path("exit-approvals/", ExitManagementView.as_view(resource="exit-approvals")),
    path("exit-withdrawals/", ExitManagementView.as_view(resource="exit-withdrawals")),
    path("exit-notice-periods/", ExitManagementView.as_view(resource="exit-notice-periods")),
    path("exit-notice-adjustments/", ExitManagementView.as_view(resource="exit-notice-adjustments")),
    path("exit-separations/", ExitManagementView.as_view(resource="exit-separations")),
    path("exit-checklists/", ExitManagementView.as_view(resource="exit-checklists")),
    path("exit-handovers/", ExitManagementView.as_view(resource="exit-handovers")),
    path("exit-project-handovers/", ExitManagementView.as_view(resource="exit-project-handovers")),
    path("exit-clearances/", ExitManagementView.as_view(resource="exit-clearances")),
    path("exit-asset-clearances/", ExitManagementView.as_view(resource="exit-asset-clearances")),
    path("exit-finance-clearances/", ExitManagementView.as_view(resource="exit-finance-clearances")),
    path("exit-interviews/", ExitManagementView.as_view(resource="exit-interviews")),
    path("exit-documents/", ExitManagementView.as_view(resource="exit-documents")),
    path("exit-settlements/", ExitManagementView.as_view(resource="exit-settlements")),
    path("exit-salary/", ExitManagementView.as_view(resource="exit-salary")),
    path("exit-encashment/", ExitManagementView.as_view(resource="exit-encashment")),
    path("exit-gratuity/", ExitManagementView.as_view(resource="exit-gratuity")),
    path("exit-recoveries/", ExitManagementView.as_view(resource="exit-recoveries")),
    path("exit-settlement-approvals/", ExitManagementView.as_view(resource="exit-settlement-approvals")),
    path("exit-payments/", ExitManagementView.as_view(resource="exit-payments")),
    path("exit-access-closures/", ExitManagementView.as_view(resource="exit-access-closures")),
    path("exit-history/", ExitManagementView.as_view(resource="exit-history")),
    path("exit-reports/", ExitManagementView.as_view(resource="exit-reports")),
    path("exit-settlement-components/", ExitManagementView.as_view(resource="exit-settlement-components")),
    path("engagement-masters/", EngagementView.as_view(resource="engagement-masters")),
    path("engagement-dashboard/", EngagementView.as_view(resource="engagement-dashboard")),
    path("engagement-budgets/", EngagementView.as_view(resource="engagement-budgets")),
    path("engagement-allocations/", EngagementView.as_view(resource="engagement-allocations")),
    path("engagement-budget-approvals/", EngagementView.as_view(resource="engagement-budget-approvals")),
    path("engagement-revisions/", EngagementView.as_view(resource="engagement-revisions")),
    path("engagement-events/", EngagementView.as_view(resource="engagement-events")),
    path("engagement-calendar/", EngagementView.as_view(resource="engagement-calendar")),
    path("engagement-registrations/", EngagementView.as_view(resource="engagement-registrations")),
    path("engagement-attendance/", EngagementView.as_view(resource="engagement-attendance")),
    path("engagement-feedback/", EngagementView.as_view(resource="engagement-feedback")),
    path("engagement-expenses/", EngagementView.as_view(resource="engagement-expenses")),
    path("engagement-expense-approvals/", EngagementView.as_view(resource="engagement-expense-approvals")),
    path("engagement-announcements/", EngagementView.as_view(resource="engagement-announcements")),
    path("engagement-celebrations/", EngagementView.as_view(resource="engagement-celebrations")),
    path("engagement-recognition/", EngagementView.as_view(resource="engagement-recognition")),
    path("engagement-appreciation/", EngagementView.as_view(resource="engagement-appreciation")),
    path("engagement-surveys/", EngagementView.as_view(resource="engagement-surveys")),
    path("engagement-suggestions/", EngagementView.as_view(resource="engagement-suggestions")),
    path("engagement-welfare/", EngagementView.as_view(resource="engagement-welfare")),
    path("engagement-reports/", EngagementView.as_view(resource="engagement-reports")),
    path("engagement-budget-lines/", EngagementView.as_view(resource="engagement-budget-lines")),
    path("compliance-masters/", ComplianceView.as_view(resource="compliance-masters")),
    path("compliance-dashboard/", ComplianceView.as_view(resource="compliance-dashboard")),
    path("company-policies/", ComplianceView.as_view(resource="company-policies")),
    path("policy-versions/", ComplianceView.as_view(resource="policy-versions")),
    path("policy-documents/", ComplianceView.as_view(resource="policy-documents")),
    path("policy-approvals/", ComplianceView.as_view(resource="policy-approvals")),
    path("policy-publishing/", ComplianceView.as_view(resource="policy-publishing")),
    path("policy-assignments/", ComplianceView.as_view(resource="policy-assignments")),
    path("policy-acknowledgements/", ComplianceView.as_view(resource="policy-acknowledgements")),
    path("my-policies/", ComplianceView.as_view(resource="my-policies")),
    path("compliance-calendar/", ComplianceView.as_view(resource="compliance-calendar")),
    path("compliance-register/", ComplianceView.as_view(resource="compliance-register")),
    path("statutory-forms/", ComplianceView.as_view(resource="statutory-forms")),
    path("compliance-submissions/", ComplianceView.as_view(resource="compliance-submissions")),
    path("compliance-renewals/", ComplianceView.as_view(resource="compliance-renewals")),
    path("grievances/", ComplianceView.as_view(resource="grievances")),
    path("grievance-resolution/", ComplianceView.as_view(resource="grievance-resolution")),
    path("disciplinary-actions/", ComplianceView.as_view(resource="disciplinary-actions")),
    path("employee-notices/", ComplianceView.as_view(resource="employee-notices")),
    path("compliance-committees/", ComplianceView.as_view(resource="compliance-committees")),
    path("confidential-cases/", ComplianceView.as_view(resource="confidential-cases")),
    path("compliance-reports/", ComplianceView.as_view(resource="compliance-reports")),
    path("payroll-masters/", PayrollManagementView.as_view()),
    path("payroll-policies/", PayrollManagementView.as_view()),
    path("payroll-periods/", PayrollManagementView.as_view()),
    path("payroll-salaries/", PayrollManagementView.as_view()),
    path("payroll-revisions/", PayrollManagementView.as_view()),
    path("payroll-inputs/", PayrollManagementView.as_view()),
    path("payroll-loans/", PayrollManagementView.as_view()),
    path("payroll-claims/", PayrollManagementView.as_view()),
    path("payroll-statutory/", PayrollManagementView.as_view()),
    path("payroll-runs/", PayrollManagementView.as_view()),
    path("payroll-approvals/", PayrollManagementView.as_view()),
    path("payroll-payments/", PayrollManagementView.as_view()),
    path("payroll-reconciliation/", PayrollManagementView.as_view()),
    path("payroll-reports/", PayrollManagementView.as_view()),
    path("leave-management/", LeaveManagementView.as_view()),
    path("attendance-management/", AttendanceManagementView.as_view()),
    path("joining/<slug:menu>/", JoiningViewSet.as_view({"get": "list"})),
    path("joining/<slug:menu>/<uuid:pk>/", JoiningViewSet.as_view({"get": "retrieve", "post": "update"})),
    path("employee-profiles/<uuid:pk>/<slug:section>/", EmployeeWorkspaceView.as_view(), name="employee-workspace"),
    path("access-dashboard/", access.DashboardView.as_view()),
    path("reset-password/", access.RedeemView.as_view()),
    path("roles/", access.RoleView.as_view(), name="hrms-roles"),
    path("me/password/", access.PasswordView.as_view(), name="hrms-password"),
    path("me/photo/", employee.MeProfilePhotoView.as_view(), name="hrms-me-photo"),
    path("me/", employee.MeView.as_view(), name="hrms-me"),
    path("attendance/punch/", attendance.WebPunchView.as_view(), name="hrms-punch"),
    path("biometric/punches/", attendance.BiometricPunchView.as_view(), name="hrms-biometric-punches"),
    path("", include(router.urls)),
]
