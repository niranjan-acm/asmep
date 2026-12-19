from django.db import IntegrityError
from rest_framework import generics, viewsets
from rest_framework.exceptions import ValidationError

from kernel.common.api import TenantScopedMixin
from kernel.common.exceptions import DomainError
from kernel.common.master_history import MasterHistory
from kernel.rbac.permissions import IsHROrAdmin
from modules.pmg.models import Project
from modules.pmg.selectors.project_selectors import list_projects
from modules.pmg.services.project_service import create_project, save_project_master

from .serializers import ProjectMasterSerializer, ProjectSerializer


class ProjectListCreateView(TenantScopedMixin, generics.ListCreateAPIView):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        projects = list_projects(status=self.request.query_params.get("status")).filter(is_active=True)
        grant = getattr(self.request.user, "active_assignment", None)
        return projects.filter(pk=grant.scope_id) if grant and grant.scope_type == "project" else projects

    def perform_create(self, serializer):
        try:
            serializer.instance = create_project(actor=self.request.user, **serializer.validated_data)
        except DomainError as exc:
            raise ValidationError({"detail": str(exc)}) from exc


class ProjectMasterViewSet(TenantScopedMixin, MasterHistory, viewsets.ModelViewSet):
    serializer_class = ProjectMasterSerializer
    permission_classes = [*TenantScopedMixin.permission_classes, IsHROrAdmin]
    http_method_names = ["get", "post", "patch", "head", "options"]
    queryset = Project.objects.none()

    def get_queryset(self):
        return Project.objects.filter(is_deleted=False).order_by("name", "pk")

    def perform_create(self, serializer):
        try:
            serializer.instance = save_project_master(
                actor=self.request.user, data=serializer.validated_data, instance=serializer.instance
            )
        except IntegrityError as exc:
            raise ValidationError("Duplicate or inconsistent project.") from exc

    perform_update = perform_create
