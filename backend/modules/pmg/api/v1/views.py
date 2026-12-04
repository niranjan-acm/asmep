from rest_framework import generics
from rest_framework.exceptions import ValidationError

from kernel.common.api import TenantScopedMixin
from kernel.common.exceptions import DomainError
from modules.pmg.selectors.project_selectors import list_projects
from modules.pmg.services.project_service import create_project

from .serializers import ProjectSerializer


class ProjectListCreateView(TenantScopedMixin, generics.ListCreateAPIView):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return list_projects(status=self.request.query_params.get("status"))

    def perform_create(self, serializer):
        try:
            serializer.instance = create_project(actor=self.request.user, **serializer.validated_data)
        except DomainError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
