import pytest
from rest_framework.test import APIClient

from kernel.events.dispatcher import dispatch_pending
from kernel.events.models import OutboxEvent
from kernel.tenancy.context import tenant_context
from modules.pmg.models import Project
from modules.pmg.services.project_service import create_project

pytestmark = pytest.mark.django_db


def test_service_creates_project_audit_and_event(tenant, user):
    with tenant_context(tenant.id):
        project = create_project(actor=user, code="P-1", name="Tower A")
        assert Project.objects.count() == 1
    assert OutboxEvent.objects.filter(event_type="pmg.project.created.v1").count() == 1
    assert project.tenant_id == tenant.id


def test_tenant_isolation(tenant, other_tenant, user):
    with tenant_context(tenant.id):
        create_project(actor=user, code="P-1", name="Mine")
    with tenant_context(other_tenant.id):
        assert Project.objects.count() == 0
    assert Project.objects.count() == 0  # fail-closed without context


def test_api_create_and_list(tenant, user):
    client = APIClient()
    client.force_authenticate(user)
    res = client.post("/api/v1/pmg/projects/", {"code": "P-2", "name": "Bridge"}, format="json")
    assert res.status_code == 201, res.content
    res = client.get("/api/v1/pmg/projects/")
    assert res.json()["count"] == 1


def test_outbox_dispatch_marks_processed(tenant, user):
    with tenant_context(tenant.id):
        create_project(actor=user, code="P-3", name="Dock")
    assert dispatch_pending() == 1
    assert OutboxEvent.objects.filter(processed_at__isnull=True).count() == 0
