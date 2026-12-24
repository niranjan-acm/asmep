from io import StringIO

import pytest
from django.core.management import call_command

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import InterviewType, RecruitmentSource
from modules.hrms.services import master_data

from . import test_role_sessions as sessions

role_setup = sessions.setup
pytestmark = pytest.mark.django_db


@pytest.fixture(
    params=[
        (RecruitmentSource, "recruitment-sources", "source", 11),
        (InterviewType, "interview-types", "type", 7),
    ]
)
def catalogue(request):
    return request.param


def test_master_validation_and_scope(world, other_tenant, catalogue):
    model, _, prefix, _ = catalogue
    code, name = f"{prefix}_code", f"{prefix}_name"
    values = {code: " test ", name: " Example "}
    with tenant_context(other_tenant.pk):
        foreign = model.objects.create(**{code: "TEST", name: "Outside"})
        with pytest.raises(DomainError):
            master_data.create(model, actor=world.admin, **values)
    with tenant_context(world.tenant.pk):
        row = master_data.create(model, actor=world.admin, **values)
        assert getattr(row, code) == "TEST"
        assert getattr(row, name) == "Example"
        assert row.created_by == world.admin
        assert not model.objects.filter(pk=foreign.pk).exists()
        for key, invalid in ((name, " "), (code, ""), (code, "A" * 21), (name, "a" * 101)):
            with pytest.raises(DomainError):
                master_data.update(row, actor=world.admin, **{key: invalid})
        with pytest.raises(DomainError):
            master_data.create(model, actor=world.admin, **{code: "test", name: "Duplicate"})


def test_master_api(role_setup, catalogue, other_tenant):
    world, _ = role_setup
    model, resource, prefix, _ = catalogue
    code, name = f"{prefix}_code", f"{prefix}_name"
    admin, _ = sessions.login(world.admin)
    url = f"/api/v1/hrms/{resource}/"
    payload = {code: " api ", name: " Example "}
    with tenant_context(other_tenant.pk):
        foreign = model.objects.create(**{code: "API", name: "Outside"})
    assert admin.get(f"{url}{foreign.pk}/").status_code == 404
    assert admin.post(url, {code: "ABC"}, format="json").status_code == 400
    response = admin.post(url, payload, format="json")
    assert response.status_code == 201, response.content
    assert response.data[code] == "API"
    assert response.data[name] == "Example"
    assert "tenant" not in response.data
    detail = url + str(response.data["id"]) + "/"
    assert admin.post(url, payload, format="json").status_code == 400
    edited = admin.patch(detail, {name: "Revised"}, format="json")
    assert edited.status_code == 200
    assert edited.data[name] == "Revised"
    assert admin.delete(detail).status_code == 204
    assert not admin.get(detail).data["is_active"]
    restored = admin.patch(detail, {"is_active": True}, format="json")
    assert restored.status_code == 200 and restored.data["is_active"]
    events = admin.get(detail + "history/")
    assert events.status_code == 200
    assert sorted(e["action"] for e in events.json()) == ["create", "deactivate", "update", "update"]
    employee, _ = sessions.login(world.emp.user)
    assert employee.post(url, payload, format="json").status_code == 403
    assert employee.get(detail + "history/").status_code == 403


def test_explicit_seed_preserves_changes(world, catalogue):
    model, resource, _, count = catalogue

    def seed(**options):
        out = StringIO()
        call_command("seed_hr_masters", tenant=world.tenant.pk, master=resource, stdout=out, **options)
        return out.getvalue()

    with tenant_context(world.tenant.pk):
        assert f"{count} missing rows" in seed(dry_run=True)
        assert not model.objects.exists()
        assert f"{count} rows created" in seed()
        row = model.objects.first()
        master_data.remove(row, actor=world.admin)
        assert "1 conflicts" in seed()
        row.refresh_from_db()
        assert not row.is_active
        assert model.objects.count() == count
