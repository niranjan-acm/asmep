from rest_framework import serializers

from modules.hrms.models import Employee, Payslip, SalaryComponent, SalaryStructure

from .base import RO


class SalaryComponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalaryComponent
        fields = ["id", "name", "kind", "calc_type", "value"]
        read_only_fields = ["id"]


class SalaryStructureSerializer(serializers.ModelSerializer):
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects)
    components = SalaryComponentSerializer(many=True, required=False)

    class Meta:
        model = SalaryStructure
        exclude = ("tenant",)
        read_only_fields = RO


class PayslipSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = Payslip
        exclude = ("tenant", "salary_structure")
        read_only_fields = [f.name for f in Payslip._meta.fields]


class PeriodSerializer(serializers.Serializer):
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    month = serializers.IntegerField(min_value=1, max_value=12)


class GenerateSerializer(PeriodSerializer):
    employees = serializers.PrimaryKeyRelatedField(queryset=Employee.objects, many=True, required=False)
