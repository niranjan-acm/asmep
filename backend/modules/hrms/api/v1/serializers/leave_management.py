from rest_framework import serializers as s

from modules.hrms import models as m


class LeaveReportQuery(s.Serializer):
    year = s.IntegerField(min_value=2000, max_value=2100)
    company = s.UUIDField(required=False)
    employee = s.UUIDField(required=False)
    department = s.UUIDField(required=False)
    branch = s.UUIDField(required=False)
    leave_type = s.UUIDField(required=False)
    state = s.CharField(required=False, max_length=16)
    start = s.DateField(required=False)
    end = s.DateField(required=False)
    report = s.CharField(required=False, max_length=32)
    export = s.ChoiceField(choices=["xlsx", "pdf"], required=False)
    mine = s.BooleanField(default=False)


class LeavePeriodInput(s.Serializer):
    company = s.PrimaryKeyRelatedField(queryset=m.Company.objects)
    start = s.DateField()
    end = s.DateField()


class LeavePolicyInput(s.Serializer):
    company = s.PrimaryKeyRelatedField(queryset=m.Company.objects)
    leave_type = s.PrimaryKeyRelatedField(queryset=m.LeaveType.objects)
    name = s.CharField(max_length=64)
    effective = s.DateField()
    frequency = s.ChoiceField(choices=["annual", "monthly", "manual"])
    stages = s.ListField(child=s.ChoiceField(choices=["approver", "manager", "head", "hr"]), min_length=1, max_length=4)
    branch = s.PrimaryKeyRelatedField(queryset=m.Branch.objects, allow_null=True, default=None)
    department = s.PrimaryKeyRelatedField(queryset=m.Department.objects, allow_null=True, default=None)
    grade = s.PrimaryKeyRelatedField(queryset=m.Grade.objects, allow_null=True, default=None)
    employment = s.CharField(max_length=32, allow_blank=True, default="")
    confirmed = s.BooleanField(required=True)
    quota = s.DecimalField(max_digits=4, decimal_places=1, min_value=0)
    maximum = s.DecimalField(max_digits=4, decimal_places=1, min_value=0)
    minimum = s.DecimalField(max_digits=4, decimal_places=1, min_value=0)
    carry = s.DecimalField(max_digits=4, decimal_places=1, min_value=0, default=0)
    retain = s.DecimalField(max_digits=4, decimal_places=1, min_value=0, default=0)
    cash_limit = s.DecimalField(max_digits=4, decimal_places=1, min_value=0, default=0)
    negative = s.DecimalField(max_digits=4, decimal_places=1, min_value=0, default=0)
    rate = s.DecimalField(max_digits=10, decimal_places=2, min_value=0, default=0)
    expiry = s.IntegerField(min_value=0, max_value=1440, default=0)
    comp_minutes = s.IntegerField(min_value=0, max_value=1440, default=0)
    document_after = s.IntegerField(min_value=0, max_value=1440, default=0)
    notice = s.IntegerField(min_value=0, max_value=1440, default=0)
    backdate = s.IntegerField(min_value=0, max_value=1440, default=0)
    sandwich = s.BooleanField(default=False)
    count_off = s.BooleanField(default=False)
    half_day = s.BooleanField(default=False)
    half_comp = s.BooleanField(default=False)
    probation = s.BooleanField(default=False)
    prorate = s.BooleanField(default=False)


class AllocationInput(s.Serializer):
    company = s.PrimaryKeyRelatedField(queryset=m.Company.objects)
    day = s.DateField()
    leave_type = s.PrimaryKeyRelatedField(queryset=m.LeaveType.objects)
    employee = s.PrimaryKeyRelatedField(queryset=m.Employee.objects, allow_null=True, default=None)
    department = s.PrimaryKeyRelatedField(queryset=m.Department.objects, allow_null=True, default=None)


class LeaveAdjustmentInput(s.Serializer):
    employee = s.PrimaryKeyRelatedField(queryset=m.Employee.objects)
    day = s.DateField()
    leave_type = s.PrimaryKeyRelatedField(queryset=m.LeaveType.objects)
    reason = s.CharField(max_length=500)
    days = s.DecimalField(max_digits=5, decimal_places=1)
    reference = s.CharField(max_length=64)


class LeaveImportInput(s.Serializer):
    company = s.PrimaryKeyRelatedField(queryset=m.Company.objects)
    day = s.DateField()
    upload = s.FileField()


class LeaveCloseInput(s.Serializer):
    period = s.PrimaryKeyRelatedField(queryset=m.LeavePeriod.objects)
    confirmed = s.BooleanField(required=True)


class LeaveClaimInput(s.Serializer):
    leave_type = s.PrimaryKeyRelatedField(queryset=m.LeaveType.objects)
    day = s.DateField()
    reason = s.CharField(max_length=500)


class CashInput(s.Serializer):
    leave_type = s.PrimaryKeyRelatedField(queryset=m.LeaveType.objects)
    days = s.DecimalField(max_digits=4, decimal_places=1, min_value=0)
    reason = s.CharField(max_length=500)
    confirmed = s.BooleanField(required=True)


class LeaveReviewInput(s.Serializer):
    id = s.UUIDField()
    note = s.CharField(max_length=500, required=False, allow_blank=True, default="")


class BenefitDecision(LeaveReviewInput):
    approve = s.BooleanField(required=True)


class LeaveExpiryInput(s.Serializer):
    company = s.PrimaryKeyRelatedField(queryset=m.Company.objects)


class LeavePreview(s.Serializer):
    start_date = s.DateField()
    end_date = s.DateField()
    leave_type = s.PrimaryKeyRelatedField(queryset=m.LeaveType.objects)
    part = s.ChoiceField(choices=["full", "am", "pm"], default="full")


COMMANDS = {
    "preview": LeavePreview,
    "period": LeavePeriodInput,
    "policy": LeavePolicyInput,
    "allocate": AllocationInput,
    "adjust": LeaveAdjustmentInput,
    "el": LeaveAdjustmentInput,
    "import": LeaveImportInput,
    "close": LeaveCloseInput,
    "claim": LeaveClaimInput,
    "cash": CashInput,
    "expire": LeaveExpiryInput,
    "review_claim": BenefitDecision,
    "review_cash": BenefitDecision,
    "return": LeaveReviewInput,
    "resubmit": LeaveReviewInput,
    "evidence": LeaveReviewInput,
}


class LeaveCommand(s.Serializer):
    op = s.CharField(max_length=32, help_text=", ".join(COMMANDS))
    payload = s.JSONField(required=False)
    upload = s.FileField(required=False)

    def validate(self, attrs):
        if attrs["op"] not in COMMANDS:
            raise s.ValidationError("Unknown leave operation.")
        payload = attrs.get("payload", {})
        if not isinstance(payload, dict):
            raise s.ValidationError("Expected a field object.")
        if "upload" in attrs:
            payload = {**payload, "upload": attrs["upload"]}
        item = COMMANDS[attrs["op"]](data=payload)
        item.is_valid(raise_exception=True)
        return {"op": attrs["op"], "payload": item.validated_data}
