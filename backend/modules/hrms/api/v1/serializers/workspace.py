"""Allowlisted, typed employee sections for the shared editor."""

from django.conf import settings
from django.utils.module_loading import import_string
from rest_framework import serializers

from kernel.audit.models import AuditLog
from modules.hrms import models as m
from modules.hrms.access import is_hr
from modules.hrms.services import onboarding as flow

SECTIONS = {
    "overview": (
        m.Employee,
        "first_name middle_name last_name work_email official_phone personal_email phone "
        "date_of_birth gender date_of_joining probation_end_date confirmation_date notice_period_days "
        "contract_end_date branch department designation grade location shift reports_to "
        "employment_type_master employee_status",
    ),
    "personal": (m.EmployeePersonalDetails, "nationality blood_group marital_status wedding_anniversary"),
    "addresses": (
        m.EmployeeAddress,
        "address_type address_line_1 address_line_2 city state country postal_code telephone mobile personal_email",
    ),
    "contacts": (m.EmployeeEmergencyContact, "contact_name mobile address relationship is_primary"),
    "family": (m.EmployeeFamilyDetails, "relationship full_name occupation date_of_birth blood_group is_dependent"),
    "education": (
        m.EmployeeQualification,
        "qualification specialization institute_name institute_location from_year to_year grade "
        "percentage is_highest_qualification document",
    ),
    "training": (m.EmployeeTraining, "organization program location from_date to_date conducted_by"),
    "experience": (
        m.EmployeeExperience,
        "organization_name designation location from_date to_date annual_ctc reason_for_leaving "
        "experience_document relieving_document",
    ),
    "skills": (m.EmployeeSkill, "skill proficiency_level experience_years is_primary remarks"),
    "languages": (m.EmployeeLanguage, "language can_read can_write can_speak"),
    "references": (m.EmployeeReference, "name address phone email designation organization"),
    "other": (
        m.EmployeeOtherInformation,
        "hobbies_interests computer_proficiency thesis_project additional_information "
        "previously_applied previous_applied_position",
    ),
    "nominees": (m.EmployeeNominee, "relationship scheme_code date_of_birth share_percent effective_from effective_to"),
    "projects": (m.EmployeeProjectAssignment, "project_id from_date to_date allocation_percent"),
    "documents": (
        m.EmployeeDocument,
        "title file document_type issue_date expiry_date issue_place issuing_country remarks",
    ),
    "bank": (m.BankDetail, "account_holder_name bank_name ifsc_code branch account_type"),
    "statutory": (m.EmployeeStatutoryDetails, "pf_applicable esi_applicable pt_jurisdiction tax_regime_code"),
    "declarations": (m.EmployeeDeclaration, "declaration_place signature_document"),
    "job-history": (m.EmployeeEmploymentHistory, "effective_date previous current"),
    "status-history": (m.EmployeeStatusHistory, "effective_date previous current"),
    "history": (None, ""),
}
PRIVATE = {
    "nominees": ["nominee_name", "guardian_details"],
    "documents": ["document_number"],
    "bank": ["account_number"],
    "statutory": ["pan", "uan", "pf_member_id", "esi_insurance_no"],
}
SINGLE = {"personal", "other", "statutory", "overview"}


class ProfileCommand(serializers.Serializer):
    operation = serializers.ChoiceField(
        choices=["submit", "return", "approve", "activate", "add", "edit", "delete", "verify"]
    )
    note = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    row_id = serializers.UUIDField(required=False)
    values = serializers.DictField(required=False)


def form(section, employee):
    model, names = SECTIONS[section]

    class Fields(serializers.ModelSerializer):
        class Meta:
            fields = tuple(names.split())
            validators = []

    Fields.Meta.model = model
    obj = Fields()
    for key, field in obj.fields.items():
        if isinstance(field, serializers.PrimaryKeyRelatedField):
            related = model._meta.get_field(key).related_model
            qs = related.objects.all()
            if related is m.EmployeeDocument:
                qs = qs.filter(employee=employee)
                if key == "signature_document":
                    qs = qs.filter(document_type__document_code="SIGNATURE")
            elif related is m.Employee:
                qs = (
                    qs.filter(company=employee.company, is_deleted=False, profile_status="active")
                    .exclude(pk=employee.pk)
                    .exclude(status__in=["resigned", "terminated"])
                )
            else:
                qs = qs.filter(is_active=True)
                if related in (m.Department, m.Branch, m.Location, m.Grade):
                    qs = qs.filter(company=employee.company)
                if related is m.Designation:
                    from django.db.models import Q

                    qs = qs.filter(Q(company=employee.company) | Q(company=None))
            field.queryset = qs
    for key in PRIVATE.get(section, []):
        obj.fields[key] = serializers.CharField(
            max_length=2000, required=key in ("account_number", "nominee_name"), write_only=True
        )
    if section == "declarations":
        obj.fields["accepted"] = serializers.BooleanField(write_only=True)
    return obj


def parse(section, employee, values, edit):
    obj = form(section, employee)
    if not values or set(values) - set(obj.fields):
        raise serializers.ValidationError({"detail": "Missing or unexpected fields."})
    obj.partial = edit
    data = obj.run_validation(values)
    if section == "declarations":
        data["signature"] = data.pop("signature_document")
        data["place"] = data.pop("declaration_place")
    return data


def descriptor(name, field):
    kind = "text"
    options = []
    if isinstance(field, serializers.PrimaryKeyRelatedField):
        kind = "select"
        if name == "language":
            options = [[str(r.pk), r.language_name] for r in field.queryset.order_by("language_name")]
        else:
            options = [[str(r.pk), r.title if isinstance(r, m.EmployeeDocument) else str(r)] for r in field.queryset]
    elif isinstance(field, serializers.ChoiceField):
        kind = "select"
        options = list(field.choices.items())
    elif isinstance(field, serializers.BooleanField):
        kind = "checkbox"
    elif isinstance(field, serializers.FileField):
        kind = "file"
    elif isinstance(field, serializers.DateField):
        kind = "date"
    elif isinstance(field, serializers.IntegerField | serializers.DecimalField):
        kind = "number"
    elif isinstance(field, serializers.EmailField):
        kind = "email"
    elif field.write_only:
        kind = "password"
    return {
        "key": name,
        "kind": kind,
        "options": options,
        "required": field.required,
        "nullable": field.allow_null,
        "private": field.write_only,
    }


def describe(actor, employee, section):
    model, _ = SECTIONS[section]
    verbs = flow.available(actor, employee, section)
    result = {
        "name": employee.full_name,
        "code": employee.employee_code,
        "state": employee.profile_status,
        "note": employee.profile_note,
        "sections": [s for s in SECTIONS if flow.allowed(actor, employee, s, "view")],
        "actions": verbs,
        "transitions": flow.transitions(actor, employee),
        "single": section in SINGLE,
        "fields": [],
        "rows": [],
        "linked": bool(employee.user_id),
    }
    if section == "history":
        events = AuditLog.objects.filter(entity_type="hrms.Employee", entity_id=str(employee.pk)).order_by(
            "-created_at"
        )[:100]
        result["rows"] = [
            {"id": r.pk, "action": r.action, "time": r.created_at, "fields": ", ".join(r.changes or {})} for r in events
        ]
        return result
    schema = form(section, employee)
    if section == "overview" and employee.profile_status != "active":
        for field in ("department", "branch", "grade", "designation"):
            schema.fields[field].help_text = "Required for submission."
    if section == "overview" and not is_hr(actor):
        for key in (
            "employee_status",
            "grade",
            "employment_type_master",
            "reports_to",
            "shift",
            "location",
            "branch",
            "department",
            "designation",
        ):
            schema.fields.pop(key, None)
    if section == "documents" and not is_hr(actor):
        schema.fields["document_type"].queryset = schema.fields["document_type"].queryset.filter(
            document_code="SIGNATURE"
        )
        schema.fields["document_type"].required = True
    if section == "declarations" and model.objects.filter(employee=employee, declaration_version=flow.VERSION).exists():
        verbs.clear()
    if section == "declarations":
        result["statement"] = flow.DECLARATION
    if section == "overview":
        rows = [employee]
    else:
        rows = model.objects.filter(employee=employee).order_by("-created_at")
        if hasattr(model, "is_active"):
            rows = rows.filter(is_active=True)
    if section in SINGLE and section != "overview":
        if rows.exists():
            verbs[:] = [v for v in verbs if v != "add"]
        else:
            verbs[:] = [v for v in verbs if v != "edit"]
    if section not in flow.READONLY:
        result["fields"] = [descriptor(name, field) for name, field in schema.fields.items()]
    if section == "projects":
        project = next(f for f in result["fields"] if f["key"] == "project_id")
        project["kind"] = "select"
        project["options"] = import_string(settings.EMPLOYEE_PROJECT_OPTIONS)(employee.company_id, employee.branch_id)
    for row in rows:
        item = (
            dict(schema.to_representation(row))
            if section != "documents"
            else {
                k: v.to_representation(getattr(row, k)) if getattr(row, k) is not None else None
                for k, v in schema.fields.items()
                if k != "file" and not v.write_only
            }
        )
        item["id"] = row.pk
        if section == "documents":
            item.update(version=row.version, filename=row.file.name.split("/")[-1])
        if section == "bank":
            item["primary"] = row.is_primary
            item["ending"] = "****" + row.account_number_last4
        if section == "statutory":
            for k in ("pan", "uan", "pf_member_id", "esi_insurance_no"):
                if getattr(row, k + "_ciphertext"):
                    item[k] = "Provided"
        if section == "declarations":
            item.update(version=row.declaration_version, accepted_at=row.accepted_at, statement=row.declaration_text)
        if hasattr(row, "verification_status"):
            item["verification"] = row.verification_status
        result["rows"].append(item)
    return result
