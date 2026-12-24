from kernel.common.master_history import MasterHistory
from modules.hrms.api.v1.serializers.core import (
    BranchSerializer,
    CompanySerializer,
    DepartmentSerializer,
    DesignationSerializer,
    DocumentTypeSerializer,
    EmployeeStatusSerializer,
    EmploymentTypeSerializer,
    GradeSerializer,
    InterviewTypeSerializer,
    LocationSerializer,
    QualificationSerializer,
    RecruitmentSourceSerializer,
    RelationshipSerializer,
    ShiftSerializer,
    SkillSerializer,
)
from modules.hrms.models import (
    Branch,
    Company,
    Department,
    Designation,
    DocumentType,
    EmployeeStatus,
    EmploymentType,
    Grade,
    InterviewType,
    Location,
    Qualification,
    RecruitmentSource,
    Relationship,
    Shift,
    Skill,
)

from .base import MasterDataViewSet


class CompanyViewSet(MasterHistory, MasterDataViewSet):
    queryset = Company.objects.none()
    serializer_class = CompanySerializer
    filter_fields = ("is_active",)


class DepartmentViewSet(MasterHistory, MasterDataViewSet):
    queryset = Department.objects.none()
    serializer_class = DepartmentSerializer
    filter_fields = ("company", "is_active")


class DesignationViewSet(MasterHistory, MasterDataViewSet):
    queryset = Designation.objects.none()
    serializer_class = DesignationSerializer
    filter_fields = ("company", "is_active")


class LocationViewSet(MasterHistory, MasterDataViewSet):
    queryset = Location.objects.none()
    serializer_class = LocationSerializer
    filter_fields = ("company", "is_active")


class ShiftViewSet(MasterDataViewSet):
    queryset = Shift.objects.none()
    serializer_class = ShiftSerializer
    filter_fields = ("is_active",)


class BranchViewSet(MasterHistory, MasterDataViewSet):
    queryset = Branch.objects.none()
    serializer_class = BranchSerializer
    filter_fields = ("company", "is_active")


class GradeViewSet(MasterHistory, MasterDataViewSet):
    queryset = Grade.objects.none()
    serializer_class = GradeSerializer
    filter_fields = ("company", "is_active")


class EmploymentTypeViewSet(MasterHistory, MasterDataViewSet):
    queryset = EmploymentType.objects.none()
    serializer_class = EmploymentTypeSerializer
    filter_fields = ("is_active",)


class EmployeeStatusViewSet(MasterHistory, MasterDataViewSet):
    queryset = EmployeeStatus.objects.none()
    serializer_class = EmployeeStatusSerializer
    filter_fields = ("is_active",)


class DocumentTypeViewSet(MasterHistory, MasterDataViewSet):
    queryset = DocumentType.objects.none()
    serializer_class = DocumentTypeSerializer
    filter_fields = ("is_active",)


class RelationshipViewSet(MasterHistory, MasterDataViewSet):
    queryset = Relationship.objects.none()
    serializer_class = RelationshipSerializer
    filter_fields = ("is_active",)


class QualificationViewSet(MasterHistory, MasterDataViewSet):
    queryset = Qualification.objects.none()
    serializer_class = QualificationSerializer
    filter_fields = ("is_active",)


class RecruitmentSourceViewSet(MasterHistory, MasterDataViewSet):
    queryset = RecruitmentSource.objects.none()
    serializer_class = RecruitmentSourceSerializer
    filter_fields = ("is_active",)


class InterviewTypeViewSet(MasterHistory, MasterDataViewSet):
    queryset = InterviewType.objects.none()
    serializer_class = InterviewTypeSerializer
    filter_fields = ("is_active",)


class SkillViewSet(MasterHistory, MasterDataViewSet):
    queryset = Skill.objects.none()
    serializer_class = SkillSerializer
    filter_fields = ("is_active",)
