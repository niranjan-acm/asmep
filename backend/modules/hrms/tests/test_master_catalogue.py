from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    Branch,
    Company,
    Department,
    Designation,
    DocumentType,
    Grade,
    Qualification,
    Relationship,
    Skill,
)

from . import test_role_sessions as sessions

role_setup = sessions.setup
login = sessions.login

pytestmark = pytest.mark.django_db


def seed(world, **options):
    out = StringIO()
    call_command("seed_hr_masters", tenant=world.tenant.pk, company=world.company.pk, stdout=out, **options)
    return out.getvalue()


def test_full_catalogue(world):
    with tenant_context(world.tenant.pk):
        Department.objects.filter(code="ENG").update(name="Engineering")
        assert "No writes" in seed(world, dry_run=True)
        assert not Grade.objects.exists() and not Qualification.objects.exists()
        seed(world)
        assert not Branch.objects.exists()
        assert Relationship.objects.count() == 15
        assert Skill.objects.count() == 64
        assert Department.objects.count() == 21
        assert Department.objects.filter(parent__code="ENG").count() == 8
        assert Designation.objects.count() == 70
        assert Designation.objects.filter(name="Piping Designer", company=world.company).exists()
        assert Grade.objects.count() == 12
        assert Qualification.objects.count() == 33
        assert DocumentType.objects.count() == 36
        assert not DocumentType.objects.filter(is_mandatory=True).exists()
        assert "0 rows created" in seed(world)
        assert Grade.objects.get(grade_code="G12").grade_level == 12


def test_scope_and_conflicts(world, other_tenant):
    with tenant_context(other_tenant.pk):
        foreign = Company.objects.create(name="Foreign")
    with pytest.raises(CommandError):
        call_command("seed_hr_masters", tenant=world.tenant.pk, company=foreign.pk)
    with pytest.raises(CommandError):
        call_command("seed_hr_masters", tenant=world.tenant.pk, master="grades")
    with tenant_context(world.tenant.pk):
        assert "conflicts" in seed(world, master="departments")
        assert Department.objects.get(code="ENG").name == "Eng"
        assert not Department.objects.filter(code="MEC").exists()
        assert not Grade.objects.exists()
    with tenant_context(other_tenant.pk):
        assert not Department.objects.exists()


def test_grade_edit_survives_seed(role_setup):
    world, _ = role_setup
    client, _ = login(world.admin)
    with tenant_context(world.tenant.pk):
        seed(world, master="grades")
        grade = Grade.objects.get(grade_code="G01")
        assert grade.created_by == world.admin
    path = f"/api/v1/hrms/grades/{grade.pk}/"
    assert client.patch(path, {"grade_name": "Support"}, format="json").status_code == 200
    assert "1 conflicts" in seed(world, master="grades")
    with tenant_context(world.tenant.pk):
        assert Grade.objects.get(pk=grade.pk).grade_name == "Support"
        assert Grade.objects.count() == 12


def test_shared_lists(world, other_tenant):
    with tenant_context(world.tenant.pk):
        for master, count in [("relationships", 15), ("skills", 64)]:
            assert f"{count} missing rows" in seed(world, master=master, dry_run=True)
            assert f"{count} rows created" in seed(world, master=master)
            assert "0 rows created" in seed(world, master=master)
        assert Relationship.objects.count() == 15
        assert Skill.objects.count() == 64
        assert Skill.objects.order_by().values("skill_category").distinct().count() == 8
        assert not Branch.objects.exists()
        Skill.objects.filter(skill_code="REVIT").update(skill_name="Custom Revit")
        assert "1 conflicts" in seed(world, master="skills")
        assert Skill.objects.get(skill_code="REVIT").skill_name == "Custom Revit"
    with tenant_context(other_tenant.pk):
        assert not Skill.objects.exists()
        assert not Relationship.objects.exists()


def test_branch_requires_company_and_explicit_selection(world):
    with pytest.raises(CommandError):
        call_command("seed_hr_masters", tenant=world.tenant.pk, master="branches")
    with tenant_context(world.tenant.pk):
        other = Company.objects.create(name="Other")
        Branch.objects.create(company=other, branch_code="MUM", branch_name="Other office")
        assert "1 missing rows" in seed(world, master="branches", dry_run=True)
        assert not Branch.objects.filter(company=world.company).exists()
        assert "1 rows created" in seed(world, master="branches")
        branch = Branch.objects.get(company=world.company)
        assert branch.branch_name == "Mumbai Office" and not branch.is_head_office
        assert branch.created_by == world.admin
        assert "1 skipped" in seed(world, master="branches")
        Branch.objects.filter(pk=branch.pk).update(is_head_office=True)
        assert "1 conflicts" in seed(world, master="branches")
        assert Branch.objects.get(pk=branch.pk).is_head_office
