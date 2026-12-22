import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from kernel.tenancy.context import tenant_context
from modules.hrms.api.v1.serializers.workspace import SECTIONS
from modules.hrms.models import Branch, DocumentType, Grade

from . import test_role_sessions as sessions

setup = sessions.setup
pytestmark = pytest.mark.django_db


def url(emp, section):
    return f"/api/v1/hrms/employee-profiles/{emp.pk}/{section}/"


def test_workspace_scope(setup):
    w, _ = setup
    admin, _ = sessions.login(w.admin)
    emp, _ = sessions.login(w.emp.user)
    for section in SECTIONS:
        response = admin.get(url(w.emp, section))
        assert response.status_code == 200, (section, response.content)
    assert emp.get(url(w.emp2, "overview")).status_code == 404
    assert emp.get(url(w.emp, "statutory")).status_code == 403
    assert (
        emp.post(url(w.emp, "overview"), {"operation": "edit", "values": {"grade": None}}, format="json").status_code
        == 403
    )
    path = url(w.emp, "addresses")
    result = emp.post(
        path, {"operation": "add", "values": {"address_type": "present", "address_line_1": "One"}}, format="json"
    )
    assert result.status_code == 200, result.content
    assert (
        emp.post(
            path, {"operation": "edit", "row_id": result.data["id"], "values": {"city": "Delhi"}}, format="json"
        ).status_code
        == 200
    )
    assert emp.get(path).data["rows"][0]["city"] == "Delhi"
    assert emp.post(path, {"operation": "delete", "row_id": result.data["id"]}, format="json").status_code == 403
    assert admin.post(path, {"operation": "delete", "row_id": result.data["id"]}, format="json").status_code == 200
    assert not emp.get(path).data["rows"]


def test_review_lock_and_history(world, client_for):
    w = world
    admin = client_for(w.admin)
    response = admin.post(
        "/api/v1/hrms/employees/",
        dict(employee_code="DRAFT", company=str(w.company.pk), first_name="Draft", date_of_joining="2026-01-01"),
        format="json",
    )
    assert response.status_code == 201, response.content
    base = f"/api/v1/hrms/employee-profiles/{response.data['id']}/"

    def send(op, **kwargs):
        return admin.post(base + "overview/", dict(operation=op, **kwargs), format="json")

    assert send("submit").status_code == 400
    with tenant_context(w.tenant.pk):
        branch = Branch.objects.create(company=w.company, branch_name="North", branch_code="N")
        grade = Grade.objects.create(company=w.company, grade_name="Test", grade_code="T", grade_level=1)
    assert (
        send(
            "edit",
            values=dict(
                branch=str(branch.pk), grade=str(grade.pk), department=str(w.dept.pk), designation=str(w.desig.pk)
            ),
        ).status_code
        == 200
    )
    assert send("submit").data["profile_status"] == "submitted"
    assert send("edit", values={"first_name": "Other"}).status_code == 403
    assert send("return", note="Check").data["profile_status"] == "returned"
    assert send("edit", values={"first_name": "Other"}).status_code == 200
    assert send("submit").status_code == 200
    assert send("approve").data["profile_status"] == "approved"
    assert send("activate").data["profile_status"] == "active"
    assert send("activate").status_code == 400
    assert admin.get(base + "history/").data["rows"]


def test_documents_and_bank(world, client_for):
    w = world
    admin = client_for(w.admin)
    with tenant_context(w.tenant.pk):
        kind = DocumentType.objects.create(document_code="TEST", document_name="Test", category="Test")
    path = url(w.emp, "documents")
    result = admin.post(
        path,
        dict(
            operation="add", title="File", file=SimpleUploadedFile("test.pdf", b"example"), document_type=str(kind.pk)
        ),
        format="multipart",
    )
    assert result.status_code == 200, result.content
    assert admin.post(path, {"operation": "verify", "row_id": result.data["id"]}, format="json").status_code == 200
    assert admin.get(path).data["rows"][0]["verification"] == "verified"
    path = url(w.emp, "bank")
    r = admin.post(
        path,
        {
            "operation": "add",
            "values": dict(
                account_holder_name="Sample", bank_name="ABC", account_number="0000007777", ifsc_code="EXAMPLE"
            ),
        },
        format="json",
    )
    assert r.status_code == 200, r.content
    res = admin.get(path)
    assert b"0000007777" not in res.content and b"ciphertext" not in res.content


def test_declaration_self_and_restricted_fields(setup):
    w, _ = setup
    emp, _ = sessions.login(w.emp.user)
    with tenant_context(w.tenant.pk):
        kind = DocumentType.objects.create(document_code="SIGNATURE", document_name="Signature", category="Personal")
    result = emp.post(
        url(w.emp, "documents"),
        dict(
            operation="add",
            title="Signature",
            file=SimpleUploadedFile("test.png", b"example"),
            document_type=str(kind.pk),
        ),
        format="multipart",
    )
    assert result.status_code == 200, result.content
    data = dict(
        operation="add", values=dict(signature_document=result.data["id"], declaration_place="Mumbai", accepted=True)
    )
    assert emp.post(url(w.emp, "declarations"), data, format="json").status_code == 200
    assert "add" not in emp.get(url(w.emp, "declarations")).data["actions"]
    bad = dict(operation="add", values={"illness_details_ciphertext": "unexpected"})
    assert emp.post(url(w.emp, "other"), bad, format="json").status_code == 400


def test_approval_right_and_own_profile(world, client_for):
    from modules.hrms.models import Employee

    with tenant_context(world.tenant.pk):
        Employee.objects.filter(pk=world.hr.pk).update(profile_status="submitted")
    client = client_for(world.hr.user)
    path = url(world.hr, "overview")
    assert "approve" not in client.get(path).data["transitions"]
    assert client.post(path, {"operation": "approve"}, format="json").status_code == 403


def test_language_seed(world):
    from django.core.management import call_command

    from modules.hrms.models import Language

    for _ in range(2):
        call_command("seed_hr_masters", tenant=world.tenant.pk, master="languages")
    with tenant_context(world.tenant.pk):
        assert Language.objects.count() == 6


def test_employee_options(world, client_for):
    from modules.hrms.models import Language

    admin = client_for(world.admin)
    with tenant_context(world.tenant.pk):
        lang = Language.objects.create(language_code="HI", language_name="Hindi")
        Language.objects.create(language_code="EN", language_name="English", is_active=False)
    languages = admin.get(url(world.emp, "languages")).data["fields"][0]
    assert languages["options"] == [[str(lang.pk), "Hindi"]]
    response = admin.post(
        "/api/v1/pmg/project-masters/",
        {"company_id": str(world.company.pk), "code": "P1", "name": "Metro"},
        format="json",
    )
    assert response.status_code == 201, response.content
    project = admin.get(url(world.emp, "projects")).data["fields"][0]
    assert project["kind"] == "select"
    assert [str(response.data["id"]), "P1 - Metro"] in project["options"]
