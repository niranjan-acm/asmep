from django.conf import settings
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import IntegrityError
from django.db.models import Q
from django.urls import path
from django.utils.module_loading import import_string
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.routers import SimpleRouter
from rest_framework.views import APIView

from kernel.accounts.access_selectors import directory, history, open_sessions
from kernel.accounts.access_service import revoke_session, save_resource
from kernel.accounts.account_service import protected, save_account
from kernel.accounts.models import AccessRole, MenuMaster, ModuleMaster, RolePermission, User, UserRole, UserRoleSession
from kernel.audit.models import AuditLog
from kernel.common.api import TenantScopedMixin
from kernel.rbac.permissions import IsTenantMember
from kernel.rbac.policy import Policy, administrator, assignments, valid_scope
from kernel.rbac.sessions import switch


class RoleAuthenticationSchema(OpenApiAuthenticationExtension):
    target_class = "kernel.rbac.sessions.RoleAuthentication"
    name = "jwtAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}


class AssignmentSummary(serializers.Serializer):
    assignment_id = serializers.UUIDField()
    name = serializers.CharField()
    scope = serializers.CharField()
    scope_id = serializers.UUIDField(allow_null=True)
    scope_label = serializers.CharField()
    scope_code = serializers.CharField(allow_null=True)
    is_default = serializers.BooleanField()


class MyRolesResponse(serializers.Serializer):
    active_assignment_id = serializers.UUIDField()
    roles = AssignmentSummary(many=True)


class NavigationMenu(serializers.Serializer):
    menuCode = serializers.CharField()
    id = serializers.UUIDField()
    label = serializers.CharField()
    icon = serializers.CharField()
    subMenuCodes = serializers.ListField(child=serializers.CharField())
    subMenus = serializers.ListField(child=serializers.CharField())
    subMenuIds = serializers.ListField(child=serializers.UUIDField())


class NavigationModule(serializers.Serializer):
    code = serializers.CharField()
    id = serializers.UUIDField()
    name = serializers.CharField()
    icon = serializers.CharField()
    menus = NavigationMenu(many=True)


class NavigationResponse(serializers.Serializer):
    modules = NavigationModule(many=True)
    actions = serializers.DictField(child=serializers.ListField(child=serializers.CharField()))


class RoleTokens(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    active_assignment_id = serializers.UUIDField(required=False)


class CurrentSession(BasePermission):
    def has_permission(self, request, view):
        return hasattr(request.user, "role_session")


class SessionView(TenantScopedMixin, APIView):
    permission_classes = [IsAuthenticated, IsTenantMember, CurrentSession]


class MyRoles(SessionView):
    @extend_schema(responses=MyRolesResponse)
    def get(self, request):
        grants = [g for g in assignments(request.user) if valid_scope(g)]
        labels = import_string(settings.ROLE_SCOPE_LABELS)(grants)
        rows = [
            {
                "assignment_id": str(g.pk),
                "name": g.role.name,
                "scope": g.scope_type,
                "scope_id": g.scope_id,
                **labels[g.pk],
                "is_default": g.is_default,
            }
            for g in grants
        ]
        return Response({"active_assignment_id": str(request.user.active_assignment.pk), "roles": rows})


class Navigation(SessionView):
    @extend_schema(responses=NavigationResponse)
    def get(self, request):
        return Response(Policy(request.user.active_assignment).navigation())


class SwitchInput(serializers.Serializer):
    assignment_id = serializers.UUIDField()


class SwitchRole(SessionView):
    @extend_schema(request=SwitchInput, responses=RoleTokens)
    def post(self, request):
        data = SwitchInput(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(switch(user=request.user, token=request.auth, **data.validated_data))


class Logout(SessionView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        switch(user=request.user, token=request.auth, assignment_id=None)
        return Response(status=204)


class AdminAccess(CurrentSession):
    def has_permission(self, request, view):
        if not super().has_permission(request, view) or not administrator(request.user):
            return False
        from kernel.rbac.policy import METHODS
        from kernel.tenancy.context import tenant_context

        with tenant_context(request.user.tenant_id):
            key = {
                "roles": "roles",
                "sessions": "users",
                "users": "users",
                "audit": "roles",
                "user-roles": "user-role-mapping",
                "modules": "module-master",
                "menus": "menu-master",
                "sub-menus": "sub-menu-master",
                "role-permissions": "action-permission",
            }
            menu = key.get(view.basename.removeprefix("access-"))
            return bool(
                menu
                and Policy(request.user.active_assignment).permits(
                    "GLOBAL", menu, "edit" if getattr(view, "action", None) == "revoke" else METHODS.get(request.method)
                )
            )


class GlobalRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccessRole
        fields = ("id", "name", "code", "description", "is_system", "is_active", "permissions")
        read_only_fields = ("is_system", "permissions")


class ModuleSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="module_name", max_length=100)
    order = serializers.IntegerField(source="sort_order", required=False)

    class Meta:
        model = ModuleMaster
        fields = ("id", "module_code", "name", "icon", "order", "is_active")


class MenuSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="label", max_length=100)
    order = serializers.IntegerField(source="sort_order", required=False)

    class Meta:
        model = MenuMaster
        fields = ("id", "module", "parent", "menu_code", "name", "icon", "url_name", "order", "is_active")


class RuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RolePermission
        fields = (
            "id",
            "role",
            "module",
            "menu",
            "can_view",
            "can_add",
            "can_edit",
            "can_delete",
            "can_approve",
            "is_active",
        )


class AssignmentListSerializer(serializers.ListSerializer):
    def to_representation(self, data):
        grants = list(data)
        labels = import_string(settings.ROLE_SCOPE_LABELS)(grants)
        return [{**self.child.to_representation(grant), **labels[grant.pk]} for grant in grants]


class UserRoleSerializer(serializers.ModelSerializer):
    scope_code = serializers.CharField(read_only=True, allow_null=True)
    scope_label = serializers.CharField(read_only=True, required=False)

    class Meta:
        model = UserRole
        list_serializer_class = AssignmentListSerializer
        fields = (
            "scope_code",
            "scope_label",
            "id",
            "role",
            "user",
            "scope_type",
            "scope_id",
            "valid_from",
            "expires_at",
            "is_default",
            "is_active",
            "revoked_at",
        )
        read_only_fields = ("revoked_at",)

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        fields["user"].queryset = User.objects.filter(
            tenant_id=getattr(getattr(request, "user", None), "tenant_id", None)
        )
        return fields


class AdminResource(TenantScopedMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsTenantMember, AdminAccess]
    child = False

    def get_queryset(self):
        model = self.serializer_class.Meta.model
        qs = model.objects.order_by("pk")
        if model is MenuMaster:
            qs = qs.filter(parent__isnull=not self.child)
        return qs

    def perform_create(self, serializer, *, deactivate=False):
        try:
            save_resource(actor=self.request.user, serializer=serializer, child=self.child, deactivate=deactivate)
        except IntegrityError as exc:
            raise ValidationError("Duplicate or inconsistent record.") from exc

    perform_update = perform_create

    def perform_destroy(self, instance):
        serializer = self.get_serializer(instance, data={}, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer, deactivate=True)


class Roles(AdminResource):
    serializer_class = GlobalRoleSerializer


class Modules(AdminResource):
    serializer_class = ModuleSerializer


class Menus(AdminResource):
    serializer_class = MenuSerializer


class SubMenus(Menus):
    child = True


class Rules(AdminResource):
    serializer_class = RuleSerializer


class Assignments(AdminResource):
    serializer_class = UserRoleSerializer


class DirectorySerializer(serializers.ModelSerializer):
    signed_in = serializers.BooleanField(read_only=True)
    protected = serializers.SerializerMethodField()
    employee_code = serializers.CharField(read_only=True, allow_null=True)
    roles = serializers.SerializerMethodField()

    def get_roles(self, obj) -> list[str]:
        return sorted({g.role.name for g in obj.directory_grants})

    def get_protected(self, obj) -> bool:
        return protected(obj) or obj.pk == self.context["request"].user.pk

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active",
            "signed_in",
            "protected",
            "employee_code",
            "roles",
        )


class AccountInput(serializers.Serializer):
    username = serializers.CharField(max_length=150, validators=[UnicodeUsernameValidator()])
    first_name = serializers.CharField(max_length=150, allow_blank=True, required=False)
    last_name = serializers.CharField(max_length=150, allow_blank=True, required=False)
    email = serializers.EmailField(max_length=254, allow_blank=True, required=False)
    is_active = serializers.BooleanField(required=False)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)
    employee_id = serializers.UUIDField(required=False)


class EmployeeChoice(serializers.Serializer):
    id = serializers.UUIDField()
    employee_code = serializers.CharField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    work_email = serializers.EmailField()


class TargetFilter(serializers.Serializer):
    user = serializers.UUIDField(required=False)


def target_id(request):
    params = TargetFilter(data=request.query_params)
    params.is_valid(raise_exception=True)
    return params.validated_data.get("user")


class SessionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")
    role_name = serializers.CharField(source="role_assignment.role.name")
    current = serializers.SerializerMethodField()

    def get_current(self, obj) -> bool:
        return obj.pk == self.context["request"].user.role_session.pk

    class Meta:
        model = UserRoleSession
        fields = ("id", "username", "role_name", "login_at", "last_switched_at", "expires_at", "current")


class HistorySerializer(serializers.ModelSerializer):
    actor = serializers.CharField(read_only=True, allow_null=True)

    class Meta:
        model = AuditLog
        fields = ("id", "created_at", "actor", "action", "entity_type", "entity_id", "target_user_id")


class AdminList(TenantScopedMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated, IsTenantMember, AdminAccess]


class Directory(AdminList):
    queryset = User.objects.none()
    serializer_class = DirectorySerializer

    def get_queryset(self):
        return directory(self.request.user.tenant_id)

    @extend_schema(request=AccountInput, responses={201: DirectorySerializer})
    def create(self, request):
        return self.write_account(request)

    @extend_schema(request=AccountInput, responses=DirectorySerializer)
    def partial_update(self, request, pk=None):
        return self.write_account(request, self.get_object().pk)

    def write_account(self, request, user_id=None):
        data = AccountInput(data=request.data, partial=bool(user_id))
        data.is_valid(raise_exception=True)
        user = save_account(actor=request.user, values=data.validated_data, user_id=user_id)
        return Response(self.get_serializer(self.get_queryset().get(pk=user.pk)).data, status=200 if user_id else 201)

    @extend_schema(responses=EmployeeChoice(many=True))
    @action(detail=False, methods=["get"], url_path="employee-options")
    def employee_options(self, request):
        from rest_framework.exceptions import PermissionDenied

        if not Policy(request.user.active_assignment).permits("GLOBAL", "user-role-mapping", "add"):
            raise PermissionDenied()
        items = import_string(settings.ACCOUNT_EMPLOYEE_OPTIONS)(request.user.tenant_id)
        return self.get_paginated_response(EmployeeChoice(self.paginate_queryset(items), many=True).data)


@extend_schema_view(list=extend_schema(parameters=[TargetFilter]))
class History(AdminList):
    serializer_class = HistorySerializer

    def get_queryset(self):
        target = target_id(self.request)
        qs = history(self.request.user.tenant_id)
        return qs.filter(Q(target_user_id=target) | Q(actor_id=target)) if target else qs


@extend_schema_view(list=extend_schema(parameters=[TargetFilter]))
class Sessions(AdminList):
    queryset = UserRoleSession.objects.none()
    serializer_class = SessionSerializer

    def get_queryset(self):
        target = target_id(self.request)
        qs = open_sessions(self.request.user.tenant_id)
        return qs.filter(user_id=target) if target else qs

    @extend_schema(request=None, responses={204: None})
    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        revoke_session(actor=request.user, session_id=self.get_object().pk)
        return Response(status=204)


router = SimpleRouter()
for prefix, resource in [
    ("users", Directory),
    ("sessions", Sessions),
    ("audit", History),
    ("roles", Roles),
    ("modules", Modules),
    ("menus", Menus),
    ("sub-menus", SubMenus),
    ("role-permissions", Rules),
    ("user-roles", Assignments),
]:
    router.register(prefix, resource, basename="access-" + prefix)

urlpatterns = [
    path("navigation/", Navigation.as_view()),
    path("my-roles/", MyRoles.as_view()),
    path("switch-role/", SwitchRole.as_view()),
    *router.urls,
]
