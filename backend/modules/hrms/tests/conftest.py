from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from kernel.accounts.models import User
from kernel.rbac.roles import Role
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Company, Department, Designation, LeaveType, Shift
from modules.hrms.services import employee_service, payroll_service

PW = "Str0ng-Pass!2026"


def next_weekday(start: date, weekday_ok=lambda d: d.weekday() < 5, step=1) -> date:
    d = start
    while not weekday_ok(d):
        d += timedelta(days=step)
    return d


@pytest.fixture
def world(tenant):
    """A tenant with company, shift, leave types and one user+employee per role."""
    admin = User.objects.create_user(username="admin", password=PW, tenant=tenant, role=Role.ADMIN)
    with tenant_context(tenant.id):
        company = Company.objects.create(name="Acme", weekly_off_days=[5, 6], timezone="Asia/Kolkata")
        shift = Shift.objects.create(name="General", start_time=time(9, 0), grace_minutes=10)
        dept = Department.objects.create(company=company, name="Eng", code="ENG")
        desig = Designation.objects.create(name="Engineer")
        for name, code, quota, paid in [("Casual", "CL", "2", True), ("LWP", "LWP", "0", False)]:
            LeaveType.objects.create(name=name, code=code, annual_quota=Decimal(quota), is_paid=paid)
        base = dict(
            company=company,
            department=dept,
            designation=desig,
            shift=shift,
            date_of_joining=date(2020, 1, 1),
        )
        ns = {}

        def mk(code, username, role, reports_to=None):
            e = employee_service.create_employee(
                actor=admin,
                employee_code=code,
                first_name=username.title(),
                reports_to=reports_to,
                **base,
            )
            employee_service.create_login(actor=admin, employee=e, username=username, password=PW, role=role)
            payroll_service.set_salary_structure(
                actor=admin,
                employee=e,
                effective_from=date(2020, 1, 1),
                basic=Decimal("30000"),
                components=[
                    {
                        "name": "PF",
                        "kind": "deduction",
                        "calc_type": "percent_of_basic",
                        "value": Decimal("10"),
                    }
                ],
            )
            e.refresh_from_db()
            return e

        ns["hr"] = mk("H1", "hr1", Role.HR)
        ns["mgr"] = mk("M1", "mgr1", Role.MANAGER)
        ns["other_mgr"] = mk("M2", "mgr2", Role.MANAGER)
        ns["emp"] = mk("E1", "emp1", Role.EMPLOYEE, reports_to=ns["mgr"])
        ns["emp2"] = mk("E2", "emp2", Role.EMPLOYEE, reports_to=ns["mgr"])
        ns["outsider"] = mk("E3", "emp3", Role.EMPLOYEE, reports_to=ns["other_mgr"])
    ns.update(tenant=tenant, admin=admin, company=company, shift=shift, dept=dept, desig=desig)
    return type("World", (), ns)


@pytest.fixture
def client_for():
    def make(user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    return make


@pytest.fixture(autouse=True)
def employee_private_key(monkeypatch):
    from cryptography.fernet import Fernet

    monkeypatch.setenv("HRMS_PRIVATE_KEY", Fernet.generate_key().decode("ascii"))
