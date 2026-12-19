import pytest
from django.core.management import call_command

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Branch, Company, EmployeeStatus, EmploymentType
from modules.hrms.services import master_data

from . import test_role_sessions as sessions

role_setup = sessions.setup
login = sessions.login

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/"


@pytest.fixture
def company_data(world):
    with tenant_context(world.tenant.pk):
        other = Company.objects.create(name="Other company")
        branch = master_data.create(
            Branch, actor=world.admin, company=world.company, branch_code="b1", branch_name="HQ", is_head_office=True
        )
        yield world, other, branch


def test_branch_integrity(company_data):
    world, other, branch = company_data
    assert branch.created_by == world.admin
    for code, office in [("B1", False), ("B2", True)]:
        with pytest.raises(DomainError):
            master_data.create(
                Branch,
                actor=world.admin,
                company=world.company,
                branch_code=code,
                branch_name="Duplicate",
                is_head_office=office,
            )
    assert (
        master_data.create(Branch, actor=world.admin, company=other, branch_code="b1", branch_name="Other").branch_code
        == "B1"
    )


def test_repeat_seed(company_data):
    world, _, _ = company_data
    for _ in range(2):
        call_command("seed_hr_masters", tenant=world.tenant.pk)
    assert EmploymentType.objects.count() == 5
    assert EmployeeStatus.objects.filter(is_terminal=True).count() == 3


def test_all_masters(role_setup):
    world, _ = role_setup
    client, _ = login(world.admin)
    company = str(world.company.pk)
    for url, payload in [
        ("companies", {"name": "Company 2", "company_code": "AA"}),
        ("branches", {"company": company, "branch_code": "A", "branch_name": "Branch"}),
        ("departments", {"company": company, "code": "DEV", "name": "Development"}),
        ("designations", {"company": company, "designation_code": "T", "name": "Tester"}),
        ("grades", {"company": company, "grade_code": "G1", "grade_name": "Junior", "grade_level": 1}),
        ("employment-types", {"type_code": "TEMP", "type_name": "Temporary"}),
        ("employee-statuses", {"status_code": "ACTIVE", "status_name": "Active"}),
        ("locations", {"company": company, "name": "Desk", "location_code": "D"}),
        (
            "document-types",
            {"document_code": "ID", "document_name": "Identity", "category": "Proof", "allowed_file_types": [".PDF"]},
        ),
        ("relationships", {"relationship_code": "S", "relationship_name": "Sibling"}),
        (
            "qualifications",
            {"qualification_code": "Q", "qualification_name": "Diploma", "qualification_level": "Diploma"},
        ),
        ("skills", {"skill_code": "S", "skill_name": "Drawing", "skill_category": "Design"}),
        ("projects", {"company_id": company, "name": "Metro", "code": "X"}),
    ]:
        path = BASE + url + "/" if url != "projects" else "/api/v1/pmg/project-masters/"
        created = client.post(path, payload, format="json")
        assert created.status_code == 201, (path, created.content)
        assert str(created.data["created_by"]) == str(world.admin.pk)
        detail = path + str(created.data["id"]) + "/"
        assert client.get(detail).status_code == 200
        for active in [False, True]:
            response = client.patch(detail, {"is_active": active}, format="json")
            assert response.status_code == 200, (path, response.content)
            assert response.data["is_active"] == active
        history = client.get(detail + "history/")
        assert history.status_code == 200, history.content
        assert len(history.json()) == 3


def test_location_and_hierarchy(company_data, client_for, other_tenant):
    world, other, branch = company_data
    client = client_for(world.hr.user)
    with tenant_context(other_tenant.pk):
        foreign = Company.objects.create(name="Outside")
    data = {"company": str(world.company.pk), "branch": str(branch.pk), "name": "A", "geofence_enabled": True}
    url = BASE + "locations/"
    assert client.post(url, data, format="json").status_code == 400
    data.update(latitude="10", longitude="15", geofence_radius=50)
    for wrong in [other, foreign]:
        assert client.post(url, {**data, "company": str(wrong.pk)}, format="json").status_code == 400
    assert client.post(url, data, format="json").status_code == 201
    client.patch(BASE + f"branches/{branch.pk}/", {"is_active": False}, format="json")
    assert client.post(url, {**data, "name": "B"}, format="json").status_code == 400
    url = BASE + "departments/"
    child = client.post(
        url,
        {"company": str(world.company.pk), "name": "Child", "code": "CH", "parent": str(world.dept.pk)},
        format="json",
    )
    assert child.status_code == 201
    assert (
        client.patch(url + str(world.dept.pk) + "/", {"parent": str(child.data["id"])}, format="json").status_code
        == 400
    )


def test_branch_scope(role_setup):
    from kernel.accounts.models import MenuMaster, ModuleMaster, RolePermission

    world, grant = role_setup
    branch = Branch.objects.create(company=world.company, branch_code="A", branch_name="North")
    world.emp2.branch = branch
    world.emp2.save()
    grant.scope_type = "branch"
    grant.scope_id = branch.pk
    grant.is_default = True
    grant.save()
    module = ModuleMaster.objects.get(module_code="HRMS")
    RolePermission.objects.create(
        module=module,
        role=grant.role,
        menu=MenuMaster.objects.get(module=module, menu_code="employee-master"),
        can_view=True,
    )
    client, _ = login(world.emp.user)
    response = client.get(BASE + "employees/")
    assert response.status_code == 200, response.content
    assert {r["id"] for r in response.json()["results"]} == {str(world.emp2.pk)}
    assert client.get(BASE + f"employees/{world.outsider.pk}/").status_code == 404
    with tenant_context(world.tenant.pk):
        branch.is_active = False
        branch.save()
    assert client.get("/api/access/my-roles/").status_code == 401


def test_project_links_and_active_locations(company_data, client_for):
    world, other, branch = company_data
    hr = client_for(world.hr.user)
    url = "/api/v1/pmg/project-masters/"
    data = {
        "name": "Drawing",
        "code": "D",
        "company_id": str(world.company.pk),
        "branch_id": str(branch.pk),
        "project_manager_id": str(world.emp.pk),
    }
    assert hr.post(url, {**data, "company_id": str(other.pk)}, format="json").status_code == 400
    assert (
        hr.post(url, {**data, "start_date": "2027-01-05", "expected_end_date": "2026-12-31"}, format="json").status_code
        == 400
    )
    saved = hr.post(url, data, format="json")
    assert saved.status_code == 201, saved.content
    item = {"company": data["company_id"], "project_id": str(saved.data["id"]), "name": "Tower"}
    assert hr.post(BASE + "locations/", item, format="json").status_code == 400
    item["branch"] = str(branch.pk)
    assert hr.post(BASE + "locations/", item, format="json").status_code == 201
    assert hr.patch(url + item["project_id"] + "/", {"is_active": False}, format="json").status_code == 200
    assert hr.post(BASE + "locations/", {**item, "name": "Other tower"}, format="json").status_code == 400


def test_menu_rights_and_role_switch(role_setup):
    from kernel.accounts.models import MenuMaster, ModuleMaster, RolePermission

    world, grant = role_setup
    module = ModuleMaster.objects.get(module_code="HRMS")
    menu = MenuMaster.objects.get(module=module, menu_code="grades")
    admin, _ = login(world.admin)
    row = admin.post(
        BASE + "grades/",
        {"company": str(world.company.pk), "grade_code": "R", "grade_name": "Review", "grade_level": 1},
        format="json",
    )
    url = BASE + "grades/" + str(row.data["id"]) + "/"
    with tenant_context(world.tenant.pk):
        role = world.admin.role_assignments.get(role__code="SUPER_ADMIN").role
        rule = RolePermission.objects.create(role=role, module=module, menu=menu, can_view=True, can_edit=True)
    assert admin.patch(url, {"is_active": False}, format="json").status_code == 403
    assert admin.patch(url, {"grade_level": 2}, format="json").status_code == 200
    with tenant_context(world.tenant.pk):
        rule.can_view = False
        rule.save()
    assert admin.get(url).status_code == 403
    assert admin.get(url + "history/").status_code == 403
    emp, _ = login(world.emp.user)
    assert emp.get(BASE + "branches/").status_code == 403
    res = emp.post("/api/access/switch-role/", {"assignment_id": str(grant.pk)}, format="json")
    emp.credentials(HTTP_AUTHORIZATION="Bearer " + res.data["access"])
    assert emp.get(BASE + "branches/").status_code == 403


def test_employee_branch_and_inactive_choices(company_data, client_for):
    world, other, branch = company_data
    hr = client_for(world.hr.user)
    url = BASE + "employees/" + str(world.emp.pk) + "/"
    assert hr.patch(url, {"branch": str(branch.pk)}, format="json").status_code == 200
    with tenant_context(world.tenant.pk):
        other_branch = Branch.objects.create(company=other, branch_name="South", branch_code="S")
    assert hr.patch(url, {"branch": str(other_branch.pk)}, format="json").status_code == 400
    assert hr.patch(BASE + f"branches/{branch.pk}/", {"is_active": False}, format="json").status_code == 200
    assert hr.patch(BASE + f"employees/{world.emp2.pk}/", {"branch": str(branch.pk)}, format="json").status_code == 400


def test_core_master_tables_and_actor_columns():
    from django.apps import apps

    expected = {
        "Branch": "branch_master",
        "DocumentType": "document_type_master",
        "Grade": "grade_master",
        "Skill": "skill_master",
        "EmploymentType": "employment_type_master",
        "EmployeeStatus": "employee_status_master",
        "Qualification": "qualification_master",
        "Relationship": "relationship_master",
        "Company": "hrms_company",
        "Location": "hrms_location",
        "Designation": "hrms_designation",
        "Department": "hrms_department",
        "Project": "pmg_project",
    }
    for model, table in expected.items():
        meta = apps.get_model("pmg" if model == "Project" else "hrms", model)._meta
        assert meta.db_table == table
        assert {"tenant_id", "id", "created_at", "updated_at", "created_by_id", "updated_by_id", "is_active"} <= {
            f.attname for f in meta.fields
        }
