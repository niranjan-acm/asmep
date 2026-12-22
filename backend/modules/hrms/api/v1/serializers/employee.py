from django.urls import reverse
from rest_framework import serializers

from kernel.rbac.roles import Role
from modules.hrms.access import is_admin, is_hr
from modules.hrms.models import BankDetail, Employee, EmployeeDocument

from .base import RO

# Hidden from managers/colleagues; visible to HR/Admin and the employee themself.
PRIVATE_FIELDS = (
    "date_of_birth",
    "personal_email",
    "address",
    "emergency_contact_name",
    "emergency_contact_phone",
)


class EmployeeSerializer(serializers.ModelSerializer):
    profile_can_edit = serializers.SerializerMethodField()

    def get_profile_can_edit(self, instance) -> bool:
        from kernel.rbac.policy import Policy

        request = self.context.get("request")
        if not request or not is_hr(request.user) or instance.profile_status in ("submitted", "approved"):
            return False
        grant = getattr(request.user, "active_assignment", None)
        if not grant:
            return True
        if not hasattr(self, "_profile_policy"):
            self._profile_policy = Policy(grant)
        return self._profile_policy.permits("HRMS", "employee-master", "edit")

    full_name = serializers.CharField(read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    designation_name = serializers.CharField(source="designation.name", read_only=True, default=None)
    manager_name = serializers.CharField(source="reports_to.full_name", read_only=True, default=None)
    username = serializers.CharField(source="user.username", read_only=True, default=None)
    role = serializers.CharField(source="user.role", read_only=True, default=None)

    class Meta:
        model = Employee
        # Keep the existing API stable until profile permissions and serializer fields ship together.
        exclude = (
            "tenant",
            "is_deleted",
            "deleted_at",
            "profile_note",
            "profile_verified_by",
            "profile_verified_at",
            "middle_name",
            "official_phone",
            "grade",
            "employment_type_master",
            "employee_status",
            "confirmation_date",
            "notice_period_days",
            "contract_end_date",
        )
        read_only_fields = (*RO, "user", "date_of_leaving")

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if instance.profile_photo:
            data["profile_photo"] = (
                (reverse("hrms-me-photo") + "?v=" + instance.profile_photo.name.split("/")[-1])
                if request and request.user.id == instance.user_id
                else None
            )
        if not request or not is_admin(request.user):
            data.pop("username", None)
        if request and not (is_hr(request.user) or instance.user_id == request.user.id):
            for f in PRIVATE_FIELDS:
                data.pop(f, None)
        return data


class LoginInfoSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    username = serializers.CharField()
    role = serializers.ChoiceField(choices=Role.choices)


class PermissionInfoSerializer(serializers.Serializer):
    manage_hr = serializers.BooleanField()
    manage_access = serializers.BooleanField()
    approve_team_requests = serializers.BooleanField()
    rights = serializers.ListField(child=serializers.CharField())


class ProfileSerializer(serializers.Serializer):
    user = LoginInfoSerializer()
    employee = EmployeeSerializer(allow_null=True)
    permissions = PermissionInfoSerializer()


class SelfProfileSerializer(serializers.Serializer):
    phone = serializers.CharField(required=False, allow_blank=True)
    personal_email = serializers.EmailField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    emergency_contact_name = serializers.CharField(required=False, allow_blank=True)
    emergency_contact_phone = serializers.CharField(required=False, allow_blank=True)
    profile_photo = serializers.ImageField(required=False, allow_null=True)


class OffboardSerializer(serializers.Serializer):
    date_of_leaving = serializers.DateField()
    status = serializers.ChoiceField(choices=[Employee.Status.RESIGNED, Employee.Status.TERMINATED])


class CreateLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)
    role = serializers.ChoiceField(choices=Role.choices, default=Role.EMPLOYEE)


class SetRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=Role.choices)


class EmployeeDocumentSerializer(serializers.ModelSerializer):
    employee = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects, required=False, help_text="HR only: upload on behalf of"
    )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.file:
            data["file"] = reverse("document-download", args=[instance.pk])
        return data

    class Meta:
        model = EmployeeDocument
        fields = (
            "id",
            "employee",
            "doc_type",
            "title",
            "file",
            "expiry_date",
            "is_verified",
            "uploaded_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (*RO, "uploaded_by", "is_verified")


class BankDetailSerializer(serializers.ModelSerializer):
    employee = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects, required=False, help_text="HR only: set for another employee"
    )

    account_number = serializers.CharField(max_length=34, min_length=5)

    class Meta:
        model = BankDetail
        fields = (
            "id",
            "employee",
            "account_holder_name",
            "bank_name",
            "account_number",
            "ifsc_code",
            "branch",
            "account_type",
            "created_at",
            "updated_at",
        )
        read_only_fields = RO

    def to_representation(self, instance):
        from modules.hrms.services.employee_records import bank_display

        data = super().to_representation(instance)
        request = self.context.get("request")
        data["account_number"] = bank_display(instance, actor=request.user if request else None)
        return data


class ProfilePhotoSerializer(serializers.Serializer):
    photo = serializers.FileField()

    def validate_photo(self, value):
        allowed = {"image/jpeg", "image/png", "image/webp"}
        if value.content_type not in allowed:
            raise serializers.ValidationError("Upload a JPG, PNG, or WebP image.")
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Profile photo must be 5 MB or smaller.")
        return value
