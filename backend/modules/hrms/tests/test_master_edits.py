import pytest

from kernel.audit.models import AuditLog
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Holiday, Location
from modules.hrms.services import attendance_service, master_data

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms"


def test_device_update_preserves_credentials_and_audits_changes(world):
    with tenant_context(world.tenant.id):
        device, _ = attendance_service.register_device(actor=world.admin, name="Lobby")
        original = device.key_hash
        master_data.update(device, actor=world.hr.user, name="Reception", is_active=False)
        device.refresh_from_db()
        assert device.key_hash == original
        log = AuditLog.objects.get(entity_id=str(device.pk), action="update")
        assert log.actor_id == world.hr.user.id
        assert log.changes == {"name": "Reception", "is_active": False}


def test_device_edit_permissions_and_private_fields(world, client_for):
    hr = client_for(world.hr.user)
    url = f"{BASE}/biometric-devices/"
    created = hr.post(url, {"name": "Lobby"}).json()
    assert created["is_active"] is True
    path = url + created["id"] + "/"
    assert client_for(world.emp.user).patch(path, {"name": "Denied"}).status_code == 403
    response = hr.patch(path, {"name": "Reception", "serial_number": "ABC", "is_active": False}, format="json")
    assert response.status_code == 200
    data = response.json()
    assert data["serial_number"] == "ABC" and data["is_active"] is False
    assert "api_key" not in data and "key_hash" not in data
    assert AuditLog.objects.filter(entity_id=created["id"], action="update", actor_id=world.hr.user.id).exists()


def test_settings_edits_keep_existing_record(world, client_for):
    with tenant_context(world.tenant.id):
        location = Location.objects.create(company=world.company, name="HQ", city="Pune")
        holiday = Holiday.objects.create(company=world.company, name="Office holiday", date="2030-01-05")
    hr = client_for(world.hr.user)
    leave = hr.get(f"{BASE}/leave-types/").json()["results"][0]
    cases = [
        ("departments", world.dept.pk, {"code": "DES"}),
        ("designations", world.desig.pk, {"level": 0}),
        ("locations", location.pk, {"city": ""}),
        ("shifts", world.shift.pk, {"grace_minutes": 0}),
        ("leave-types", leave["id"], {"annual_quota": "5.5", "is_paid": False}),
        ("holidays", holiday.pk, {"is_optional": True}),
    ]
    for resource, pk, fields in cases:
        path = f"{BASE}/{resource}/{pk}/"
        assert client_for(world.emp.user).patch(path, fields, format="json").status_code == 403
        res = hr.patch(path, fields, format="json")
        assert res.status_code == 200, res.content
        row = hr.get(path).json()
        assert row["id"] == str(pk)
        assert fields.items() <= row.items()


def test_custom_role_edit_replaces_permissions(world, client_for):
    admin = client_for(world.admin)
    url = f"{BASE}/roles/"
    role = admin.post(url, {"name": "Original", "permissions": ["employee.view"]}, format="json").json()
    updated = {**role, "name": "Updated", "permissions": ["leave.approve"]}
    assert admin.post(url, updated, format="json").status_code == 200
    assert admin.get(url).json()["roles"] == [updated]


def test_company_code_scope_and_audit(world, other_tenant):
    from kernel.common.exceptions import DomainError
    from modules.hrms.models import Company

    with tenant_context(world.tenant.id):
        first = master_data.create(Company, actor=world.admin, name="First", company_code=" demo ", pan="ABCDE1234F")
        assert first.company_code == "DEMO"
        assert "ABCDE1234F" not in str(AuditLog.objects.get(entity_id=str(first.pk)).changes)
        with pytest.raises(DomainError):
            master_data.create(Company, actor=world.admin, name="Second", company_code="demo")
    with tenant_context(other_tenant.id):
        assert Company.objects.create(name="Independent", company_code="DEMO").tenant_id == other_tenant.id
        assert not Company.objects.filter(pk=first.pk).exists()


def test_company_master_api(world, client_for):
    path = f"{BASE}/companies/"
    hr = client_for(world.hr.user)
    staff = client_for(world.emp.user)
    data = {
        "name": "Display",
        "legal_name": "Registered",
        "company_code": "co1",
        "pan": "abcde1234f",
        "incorporation_date": "2020-01-01",
        "weekly_off_days": [6, 5, 6],
    }
    assert staff.post(path, data, format="json").status_code == 403
    result = hr.post(path, data, format="json")
    assert result.status_code == 201, result.content
    assert result.data["weekly_off_days"] == [5, 6]
    assert result.data["company_code"] == "CO1"
    assert result.data["pan"] == "ABCDE1234F"
    detail = path + str(result.data["id"]) + "/"
    assert "pan" not in staff.get(detail).data
    assert hr.patch(detail, {"gstin": "bad"}, format="json").status_code == 400
    assert hr.patch(detail, {"is_active": False}, format="json").data["is_active"] is False
    assert hr.patch(detail, {"is_active": True}, format="json").data["is_active"] is True
