from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import access, attendance, candidate, core, ctc, employee, interview, leave, offer, payroll, recruitment
from .views.onboarding_portal import PortalViewSet
from .views.onboarding_review import JoiningViewSet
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
