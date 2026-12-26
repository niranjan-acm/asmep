from decimal import Decimal

from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers

from modules.hrms.models import CTCAllowanceSlab, CTCConfiguration, CTCProfessionalTaxSlab, CTCProposal
from modules.hrms.services.ctc_calculator import Mode
from modules.hrms.services.ctc_service import RATES


class AllowanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = CTCAllowanceSlab
        fields = ("gross_from", "conveyance", "medical")


class TaxSerializer(serializers.ModelSerializer):
    location = serializers.UUIDField(source="location_id")

    class Meta:
        model = CTCProfessionalTaxSlab
        fields = ("gross_from", "location", "amount")


class ConfigurationSerializer(serializers.ModelSerializer):
    allowance_slabs = AllowanceSerializer(many=True, read_only=True)
    professional_tax_slabs = TaxSerializer(many=True, read_only=True)

    class Meta:
        model = CTCConfiguration
        fields = (
            "id",
            "company",
            "name",
            "version",
            "effective_from",
            "status",
            *RATES,
            "allowance_slabs",
            "professional_tax_slabs",
        )


def money_field():
    return serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))


class AllowanceInput(serializers.Serializer):
    gross_from = money_field()
    conveyance = money_field()
    medical = money_field()


class TaxInput(serializers.Serializer):
    location = serializers.UUIDField()
    gross_from = money_field()
    amount = money_field()


class ConfigurationInput(serializers.Serializer):
    company = serializers.UUIDField()
    name = serializers.CharField(max_length=120)
    effective_from = serializers.DateField()
    allowance_slabs = AllowanceInput(many=True, allow_empty=False, max_length=100)
    professional_tax_slabs = TaxInput(many=True, max_length=500)

    def get_fields(self):
        result = super().get_fields()
        for key in RATES:
            if key.endswith("_percent"):
                result[key] = serializers.DecimalField(
                    max_digits=7,
                    decimal_places=4,
                    min_value=Decimal("0"),
                    max_value=Decimal("100"),
                )
            else:
                result[key] = money_field()
        return result


class CTCCompany(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()


class CTCLocation(CTCCompany):
    company = serializers.UUIDField()


@extend_schema_serializer(many=False)
class CTCSetupSerializer(serializers.Serializer):
    companies = CTCCompany(many=True)
    locations = CTCLocation(many=True)
    versions = ConfigurationSerializer(many=True)


class CTCBaseline(serializers.Serializer):
    current = serializers.CharField(allow_null=True)
    expected = serializers.CharField(allow_null=True)


class CTCSnapshotSerializer(CTCBaseline):
    application = serializers.UUIDField()
    configuration = serializers.UUIDField()
    version = serializers.IntegerField()
    inputs = serializers.DictField(child=serializers.CharField())
    monthly = serializers.DictField(child=serializers.CharField())
    annual = serializers.DictField(child=serializers.CharField())
    hike_percent = serializers.CharField(allow_null=True)
    tax_source = serializers.CharField()


class ProposalSerializer(serializers.ModelSerializer):
    snapshot = CTCSnapshotSerializer(read_only=True)

    class Meta:
        model = CTCProposal
        fields = ("id", "revision", "created_at", "finalized_at", "snapshot")


class CalculationInput(serializers.Serializer):
    mode = serializers.ChoiceField(choices=[item.value for item in Mode])
    amount = money_field()
    monthly_professional_tax = money_field()
    monthly_reimbursement = money_field()
    annual_estimated_tds = money_field()
    annual_variable_pay = money_field()


class ApplicationInput(serializers.Serializer):
    application = serializers.UUIDField()


class PreviewInput(ApplicationInput):
    inputs = CalculationInput()


class SaveInput(PreviewInput):
    reviewed = serializers.DictField()
    revision = serializers.IntegerField(min_value=0)


class FinalizeInput(ApplicationInput):
    proposal = serializers.UUIDField()


@extend_schema_serializer(many=False)
class CTCWorkspaceSerializer(CTCBaseline):
    version = serializers.IntegerField(allow_null=True)
    automatic_pt = serializers.BooleanField()
    history = ProposalSerializer(many=True)
