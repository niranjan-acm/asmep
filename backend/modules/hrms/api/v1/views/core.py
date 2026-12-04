from modules.hrms.api.v1.serializers.core import (
    CompanySerializer,
    DepartmentSerializer,
    DesignationSerializer,
    LocationSerializer,
    ShiftSerializer,
)
from modules.hrms.models import Company, Department, Designation, Location, Shift

from .base import MasterDataViewSet


class CompanyViewSet(MasterDataViewSet):
    queryset = Company.objects.none()
    serializer_class = CompanySerializer


class DepartmentViewSet(MasterDataViewSet):
    queryset = Department.objects.none()
    serializer_class = DepartmentSerializer
    filter_fields = ("company", "is_active")


class DesignationViewSet(MasterDataViewSet):
    queryset = Designation.objects.none()
    serializer_class = DesignationSerializer
    filter_fields = ("is_active",)


class LocationViewSet(MasterDataViewSet):
    queryset = Location.objects.none()
    serializer_class = LocationSerializer
    filter_fields = ("company", "is_active")


class ShiftViewSet(MasterDataViewSet):
    queryset = Shift.objects.none()
    serializer_class = ShiftSerializer
    filter_fields = ("is_active",)
