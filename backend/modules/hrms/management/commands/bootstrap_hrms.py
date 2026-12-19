"""Create a tenant, an admin login and sensible HRMS defaults (optionally demo data).

    python manage.py bootstrap_hrms --tenant-slug acme --tenant-name "Acme Engineering" \
        --admin-username admin --admin-password 'Admin@12345' --demo
"""

from datetime import date, time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from kernel.audit.services import record_audit
from kernel.rbac.roles import Role
from kernel.tenancy.context import tenant_context
from kernel.tenancy.models import Tenant
from modules.hrms.models import (
    Company,
    Department,
    Designation,
    Holiday,
    LeaveType,
    Location,
    Shift,
)
from modules.hrms.services import employee_service, payroll_service

User = get_user_model()
DEMO_PASSWORD = "Demo@12345"


class Command(BaseCommand):
    help = "Bootstrap a tenant with an admin user and HRMS defaults."

    def add_arguments(self, parser):
        parser.add_argument("--tenant-name", default="Acme Engineering")
        parser.add_argument("--tenant-slug", default="acme")
        parser.add_argument("--admin-username", default="admin")
        parser.add_argument("--admin-password", required=True)
        parser.add_argument("--demo", action="store_true", help="Also create HR, manager, employee demo users")

    @transaction.atomic
    def handle(self, *args, **o):
        if Tenant.objects.filter(slug=o["tenant_slug"]).exists():
            raise CommandError(f"Tenant '{o['tenant_slug']}' already exists.")
        try:
            validate_password(o["admin_password"], User(username=o["admin_username"]))
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        tenant = Tenant.objects.create(name=o["tenant_name"], slug=o["tenant_slug"])
        admin = User.objects.create_user(
            username=o["admin_username"],
            password=o["admin_password"],
            tenant=tenant,
            role=Role.ADMIN,
        )
        with tenant_context(tenant.id):
            record_audit(actor=admin, action="bootstrap_admin", entity_type="accounts.User", entity_id=admin.id)
            company = Company.objects.create(name=o["tenant_name"], weekly_off_days=[5, 6])
            Shift.objects.create(name="General", start_time=time(9, 0), end_time=time(18, 0))
            for name, code, quota, paid, carry in [
                ("Casual Leave", "CL", "12", True, False),
                ("Sick Leave", "SL", "10", True, False),
                ("Earned Leave", "EL", "15", True, True),
                ("Leave Without Pay", "LWP", "0", False, False),
            ]:
                LeaveType.objects.create(
                    name=name,
                    code=code,
                    annual_quota=Decimal(quota),
                    is_paid=paid,
                    carry_forward=carry,
                    max_carry_forward=Decimal("5") if carry else Decimal("0"),
                )
            Holiday.objects.create(company=company, date=date(date.today().year, 1, 26), name="Republic Day")
            if o["demo"]:
                self._demo(admin, company)
        self.stdout.write(self.style.SUCCESS(f"Tenant '{tenant.slug}' ready. Admin login: {admin.username}"))
        if o["demo"]:
            self.stdout.write(f"Demo logins (password {DEMO_PASSWORD}): hr1 / manager1 / emp1 / emp2")

    def _demo(self, admin, company):
        shift = Shift.objects.get(name="General")
        dept = Department.objects.create(company=company, name="Engineering", code="ENG")
        loc = Location.objects.create(company=company, name="Head Office", city="Ranchi")
        des = {
            n: Designation.objects.create(name=n, level=lv)
            for n, lv in [("HR Manager", 3), ("Engineering Manager", 3), ("Engineer", 1)]
        }
        base = dict(
            company=company,
            department=dept,
            location=loc,
            shift=shift,
            date_of_joining=date(2024, 1, 1),
        )

        def make(code, first, last, desig, username, role, reports_to=None):
            e = employee_service.create_employee(
                actor=admin,
                employee_code=code,
                first_name=first,
                last_name=last,
                work_email=f"{username}@example.com",
                designation=des[desig],
                reports_to=reports_to,
                **base,
            )
            employee_service.create_login(actor=admin, employee=e, username=username, password=DEMO_PASSWORD, role=role)
            payroll_service.set_salary_structure(
                actor=admin,
                employee=e,
                effective_from=date(2024, 1, 1),
                basic=Decimal("50000"),
                components=[
                    {
                        "name": "HRA",
                        "kind": "earning",
                        "calc_type": "percent_of_basic",
                        "value": Decimal("40"),
                    },
                    {
                        "name": "Provident Fund",
                        "kind": "deduction",
                        "calc_type": "percent_of_basic",
                        "value": Decimal("12"),
                    },
                    {
                        "name": "Professional Tax",
                        "kind": "deduction",
                        "calc_type": "fixed",
                        "value": Decimal("200"),
                    },
                ],
            )
            return e

        make("E001", "Hina", "Rao", "HR Manager", "hr1", Role.HR)
        mgr = make("E002", "Manoj", "Singh", "Engineering Manager", "manager1", Role.MANAGER)
        make("E003", "Esha", "Kumar", "Engineer", "emp1", Role.EMPLOYEE, reports_to=mgr)
        make("E004", "Ravi", "Verma", "Engineer", "emp2", Role.EMPLOYEE, reports_to=mgr)
