from rest_framework import serializers

from modules.hrms.models import Company, Employee, Location


class ReportQuery(serializers.Serializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects, required=False)
    month = serializers.DateField()
    export = serializers.BooleanField(default=False)

    def validate_month(self, value):
        if value.year >= 9999:
            raise serializers.ValidationError("Choose a supported month.")
        return value


class PolicyInput(serializers.Serializer):
    effective = serializers.DateField()
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects, allow_null=True, default=None)
    start = serializers.TimeField()
    end = serializers.TimeField()
    full = serializers.IntegerField(min_value=1, max_value=1440)
    half = serializers.IntegerField(min_value=1, max_value=1440)
    grace = serializers.IntegerField(min_value=0, max_value=1440)
    window = serializers.IntegerField(min_value=0, max_value=365)


class EmployeeDay(serializers.Serializer):
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects)
    day = serializers.DateField()


class ManualInput(EmployeeDay):
    start = serializers.TimeField()
    end = serializers.TimeField()
    reason = serializers.CharField(max_length=255)
    mode = serializers.ChoiceField(choices=["Office", "WFH", "OD"])


class OvertimeInput(EmployeeDay):
    minutes = serializers.IntegerField(min_value=1)
    approve = serializers.BooleanField(required=True)


class PeriodInput(serializers.Serializer):
    month = serializers.DateField()
    reason = serializers.CharField(max_length=255)
    locked = serializers.BooleanField(required=True)
    reconciled = serializers.BooleanField(required=True)


class ImportInput(serializers.Serializer):
    upload = serializers.FileField()


INPUTS = {
    "policy": PolicyInput,
    "manual": ManualInput,
    "overtime": OvertimeInput,
    "period": PeriodInput,
    "import": ImportInput,
}


class AttendanceCommand(serializers.Serializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects)
    op = serializers.ChoiceField(choices=list(INPUTS))
    effective = serializers.DateField(required=False)
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects, allow_null=True, required=False)
    start = serializers.TimeField(required=False)
    end = serializers.TimeField(required=False)
    full = serializers.IntegerField(required=False)
    half = serializers.IntegerField(required=False)
    grace = serializers.IntegerField(required=False)
    window = serializers.IntegerField(required=False)
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects, required=False)
    day = serializers.DateField(required=False)
    reason = serializers.CharField(required=False)
    mode = serializers.CharField(required=False)
    minutes = serializers.IntegerField(required=False)
    approve = serializers.BooleanField(required=False)
    month = serializers.DateField(required=False)
    locked = serializers.BooleanField(required=False)
    reconciled = serializers.BooleanField(required=False)
    upload = serializers.FileField(required=False)

    def validate(self, attrs):
        payload = INPUTS[attrs["op"]](data=self.initial_data)
        payload.is_valid(raise_exception=True)
        return {"company": attrs["company"], "op": attrs["op"], "payload": payload.validated_data}
