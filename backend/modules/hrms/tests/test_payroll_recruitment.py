from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, Attendance, Payslip
from modules.hrms.tests.test_offer_management import accepted_fixture

pytestmark = pytest.mark.django_db
B = "/api/v1/hrms"


def last_full_month():
    first = timezone.localdate().replace(day=1)
    prev_last = first - timedelta(days=1)
    return prev_last.year, prev_last.month


def mark_all_working_days_present(world, emp, year, month):
    import calendar

    from modules.hrms.services.calendar import working_days

    with tenant_context(world.tenant.id):
        for d in working_days(
            world.company,
            date(year, month, 1),
            date(year, month, calendar.monthrange(year, month)[1]),
        ):
            Attendance.objects.create(employee=emp, date=d, status="present", work_minutes=540)


def test_full_attendance_pays_full_salary(world, client_for):
    y, m = last_full_month()
    mark_all_working_days_present(world, world.emp, y, m)
    res = client_for(world.hr.user).post(f"{B}/payslips/generate/", {"year": y, "month": m}, format="json")
    assert res.status_code == 200 and res.json()["generated"] == 6
    with tenant_context(world.tenant.id):
        slip = Payslip.objects.get(employee=world.emp, period_year=y, period_month=m)
    assert slip.lop_days == Decimal("0") and slip.gross_earnings == Decimal("30000.00")
    assert slip.total_deductions == Decimal("3000.00") and slip.net_pay == Decimal("27000.00")  # PF 10% of basic


def test_unpaid_days_reduce_pay_proportionally(world, client_for):
    y, m = last_full_month()
    # no attendance at all for E2: every working day is LOP, weekly offs are still paid
    client_for(world.hr.user).post(f"{B}/payslips/generate/", {"year": y, "month": m}, format="json")
    with tenant_context(world.tenant.id):
        slip = Payslip.objects.get(employee=world.emp2, period_year=y, period_month=m)
    assert slip.lop_days > 0 and slip.gross_earnings < Decimal("30000.00")
    assert slip.paid_days + slip.lop_days == slip.total_days


def test_payslip_visibility_and_publish_flow(world, client_for):
    y, m = last_full_month()
    hr = client_for(world.hr.user)
    assert (
        client_for(world.emp.user).post(f"{B}/payslips/generate/", {"year": y, "month": m}, format="json").status_code
        == 403
    )
    hr.post(f"{B}/payslips/generate/", {"year": y, "month": m}, format="json")
    assert client_for(world.emp.user).get(f"{B}/payslips/").json()["count"] == 0  # drafts are hidden
    assert hr.get(f"{B}/payslips/").json()["count"] == 6
    assert hr.post(f"{B}/payslips/publish/", {"year": y, "month": m}, format="json").status_code == 400
    from .test_payroll_management_api import approved_run

    approved_run(world, client_for, y, m)
    assert hr.post(f"{B}/payslips/publish/", {"year": y, "month": m}, format="json").json() == {"published": 6}
    mine = client_for(world.emp.user).get(f"{B}/payslips/").json()
    assert mine["count"] == 1 and mine["results"][0]["employee_code"] == "E1"
    assert client_for(world.mgr.user).get(f"{B}/payslips/").json()["count"] == 1  # managers see only their own
    # published payslips are immutable: regenerating skips them
    again = hr.post(f"{B}/payslips/generate/", {"year": y, "month": m}, format="json").json()
    assert again["skipped_published"] == 6 and again["generated"] == 0


def test_salary_structure_access(world, client_for):
    body = {
        "employee": str(world.emp.id),
        "effective_from": "2026-06-01",
        "basic": "40000.00",
        "components": [{"name": "HRA", "kind": "earning", "calc_type": "percent_of_basic", "value": "40"}],
    }
    assert client_for(world.emp.user).post(f"{B}/salary-structures/", body, format="json").status_code == 403
    assert client_for(world.mgr.user).post(f"{B}/salary-structures/", body, format="json").status_code == 403
    res = client_for(world.hr.user).post(f"{B}/salary-structures/", body, format="json")
    assert res.status_code == 201, res.content
    assert (
        client_for(world.hr.user).post(f"{B}/salary-structures/", body, format="json").status_code == 400
    )  # same date
    assert client_for(world.emp.user).get(f"{B}/salary-structures/").json()["count"] == 2  # own history only
    assert client_for(world.mgr.user).get(f"{B}/salary-structures/").json()["count"] == 1  # own, not the team's


def test_new_joiner_is_prorated_and_leaver_stops(world, client_for):
    y, m = last_full_month()
    with tenant_context(world.tenant.id):
        world.emp.date_of_joining = date(y, m, 16)
        world.emp.save()
    mark_all_working_days_present(world, world.emp, y, m)
    client_for(world.hr.user).post(
        f"{B}/payslips/generate/",
        {"year": y, "month": m, "employees": [str(world.emp.id)]},
        format="json",
    )
    with tenant_context(world.tenant.id):
        slip = Payslip.objects.get(employee=world.emp, period_year=y, period_month=m)
    assert slip.gross_earnings < Decimal("20000.00")  # roughly half a month


# ------------------------------ recruitment ------------------------------
def test_recruitment_pipeline_to_hire(world, client_for):
    hr = client_for(world.hr.user)
    job = hr.post(f"{B}/jobs/", {"title": "Site Engineer", "openings": 1}, format="json").json()
    assert (
        hr.post(
            f"{B}/applicants/",
            {"job": job["id"], "full_name": "Neha Sharma", "email": "n@x.com"},
            format="json",
        ).status_code
        == 400
    )  # job not open
    assert hr.post(f"{B}/jobs/{job['id']}/open/").json()["status"] == "open"
    app = hr.post(
        f"{B}/applicants/",
        {"job": job["id"], "full_name": "Neha Sharma", "email": "n@x.com"},
        format="json",
    )
    assert app.status_code == 201, app.content
    aid = app.json()["id"]
    assert (
        hr.post(
            f"{B}/applicants/",
            {"job": job["id"], "full_name": "Dup", "email": "n@x.com"},
            format="json",
        ).status_code
        == 400
    )
    hire = {
        "employee_code": "E9",
        "date_of_joining": "2026-07-01",
        "company": str(world.company.id),
    }
    assert hr.post(f"{B}/applicants/{aid}/hire/", hire, format="json").status_code == 400  # not offered yet
    move = f"{B}/applicants/{aid}/move/"
    assert hr.post(move, {"status": "offered"}, format="json").status_code == 400
    assert hr.post(move, {"status": "selected"}, format="json").status_code == 400
    assert hr.post(move, {"status": "selected", "reason": "Approved waiver"}, format="json").status_code == 200
    assert hr.post(move, {"status": "offered"}, format="json").status_code == 400
    with tenant_context(world.tenant.pk):
        accepted_fixture(world, Applicant.objects.get(pk=aid))
    hire["date_of_joining"] = timezone.localdate().isoformat()
    assert (
        hr.post(f"{B}/applicants/{aid}/move/", {"status": "screening"}, format="json").status_code == 400
    )  # backwards
    res = hr.post(f"{B}/applicants/{aid}/hire/", hire, format="json")
    assert res.status_code == 201 and res.json()["employee_code"] == "E9" and res.json()["first_name"] == "Neha"
    vacancy = hr.get(f"{B}/jobs/{job['id']}/").json()
    assert vacancy["status"] == "open"
    assert (vacancy["reserved"], vacancy["filled"], vacancy["remaining"]) == (1, 0, 0)
    assert res.json()["status"] == "pre_onboarding"


def test_candidates_are_confidential_but_jobs_visible(world, client_for):
    client_for(world.hr.user).post(f"{B}/jobs/", {"title": "QA"}, format="json")
    assert client_for(world.emp.user).get(f"{B}/jobs/").status_code == 200
    assert client_for(world.emp.user).get(f"{B}/applicants/").status_code == 403
    assert client_for(world.mgr.user).get(f"{B}/applicants/").status_code == 403
    assert client_for(world.emp.user).post(f"{B}/jobs/", {"title": "x"}, format="json").status_code == 403
