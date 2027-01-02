from rest_framework import serializers as s

from modules.hrms.selectors.payroll_reports import REPORTS


def amount_field():
    return s.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)


class PayrollLine(s.Serializer):
    name = s.CharField(max_length=80)
    value = amount_field()
    kind = s.RegexField(r"^(earning|deduction)$")
    calc_type = s.RegexField(r"^(fixed|percent_of_basic)$")


class PayrollQuery(s.Serializer):
    company = s.UUIDField(required=False)
    employee = s.UUIDField(required=False)
    month = s.DateField()
    menu = s.CharField(max_length=80)
    report = s.CharField(default="Monthly salary")

    def validate_month(self, value):
        if value.day != 1 or not 2000 <= value.year <= 2100:
            raise s.ValidationError("Choose a valid month start.")
        return value

    def validate_report(self, value):
        if value not in REPORTS:
            raise s.ValidationError("Unknown report.")
        return value


class PayrollCommand(PayrollQuery):
    op = s.CharField(max_length=32)
    version = s.IntegerField(min_value=0, default=0)
    id = s.UUIDField(required=False)
    name = s.CharField(max_length=120, default="", allow_blank=True)
    reference = s.CharField(max_length=120, default="", allow_blank=True)
    reason = s.CharField(max_length=1000, default="", allow_blank=True)
    source = s.RegexField(r"^(manual|ctc|template|comp)$", default="manual")
    kind = s.RegexField(r"^(earning|deduction|employer)$", default="deduction")
    basis = s.RegexField(r"^(fixed|basic|gross)$", default="fixed")
    employees = s.ListField(child=s.UUIDField(), default=list)
    components = PayrollLine(many=True, default=list)
    effective = s.DateField(required=False)
    active = s.BooleanField(default=True)
    cutoff = s.IntegerField(min_value=1, max_value=31, default=31)
    amount = amount_field()
    limit = s.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)
    floor = s.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)
    ceiling = s.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)
    installment = s.DecimalField(max_digits=12, decimal_places=2, min_value=0, default=0)

    def validate(self, attrs):
        if attrs["source"] == "comp" and attrs["menu"] != "payroll-encashment":
            raise s.ValidationError("Use Payroll Encashment for comp-off.")
        if attrs["op"] in (
            "approve_rule",
            "reject_rule",
            "approve_salary",
            "reject_salary",
            "match",
            "approve_input",
            "reject_input",
        ) and not attrs.get("id"):
            raise s.ValidationError("Select a record.")
        if attrs["op"] != "read" and not attrs.get("company"):
            raise s.ValidationError("Select a company.")
        if attrs["op"] in ("rule", "salary") and not attrs.get("effective"):
            raise s.ValidationError("Choose the effective date.")
        if attrs["ceiling"] and attrs["ceiling"] < attrs["floor"]:
            raise s.ValidationError("Check the gross pay range.")
        names = [line["name"].casefold() for line in attrs["components"]]
        if "basic" in names or len(set(names)) != len(names):
            raise s.ValidationError("Use distinct component names and enter basic separately.")
        return attrs


class PayrollResult(s.Serializer):
    saved = s.BooleanField(required=False)
    rows = s.ListField(child=s.DictField(), required=False)
    data = s.CharField(required=False)
    filename = s.CharField(required=False)
    companies = s.ListField(child=s.DictField(), required=False)
    status = s.CharField(required=False)
    version = s.IntegerField(required=False)
    blockers = s.ListField(child=s.CharField(), required=False)
    totals = s.DictField(required=False)
    reports = s.ListField(child=s.CharField(), required=False)
    people = s.ListField(child=s.DictField(), required=False)
    templates = s.ListField(child=s.DictField(), required=False)
    comp = s.ListField(child=s.DictField(), required=False)
    cash = s.ListField(child=s.DictField(), required=False)
    history = s.ListField(child=s.DictField(), required=False)
    add = s.BooleanField(required=False)
    approve = s.BooleanField(required=False)
    cutoff = s.DateField(required=False)
