from base64 import b64decode

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.tests.test_onboarding_profile import setup_portal

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/"
URL = BASE + "onboarding-portal/joining/"
PNG = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


@pytest.fixture
def access(world, settings, monkeypatch):
    case, token = setup_portal(world, settings, monkeypatch)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Onboarding " + token)
    return case, client


def test_upload_and_replay(access, world):
    case, client = access
    revision = client.get(URL).json()["revision"]
    data = dict(op="attach", slot="photo", code="PHOTO", revision=revision, file=SimpleUploadedFile("photo.png", PNG))
    assert client.post(URL, data, format="multipart").status_code == 200
    with tenant_context(world.tenant.pk):
        item = m.JoiningEvidence.objects.get(case=case)
        assert PNG not in bytes(item.content)
    read = dict(op="document", id=str(item.pk), revision=revision)
    assert 400 <= client.post(URL, read, format="json").status_code < 500
    read["revision"] += 1
    assert client.post(URL, read, format="json").content == PNG


@pytest.mark.parametrize(
    "menu",
    ["joining-forms", "document-verification", "joining-confirmation", "appointment-letters", "employee-activation"],
)
def test_scope(access, world, menu, client_for):
    case, client = access
    path = BASE + "joining/" + menu + "/" + str(case.pk) + "/"
    assert client.get(path).status_code in (401, 403)
    assert client_for(world.emp.user).get(path).status_code in (401, 403)
    response = client_for(world.admin).get(path)
    assert response.status_code == 200
    assert response.json()["stage"] == "editing"


def test_employee_cannot_set_policy_or_skip_submission(access, world, client_for):
    case, client = access
    path = BASE + "joining/joining-forms/" + str(case.pk) + "/"
    data = dict(op="configure", revision=0, data=dict(epf="yes", epf_code="TEST", esic="no"))
    assert client.post(URL, data, format="json").status_code >= 400
    assert client_for(world.admin).post(path, data, format="json").status_code == 200
    assert client.get(URL).json()["forms"]["epf"]["required"] == "yes"
    command = dict(op="form", revision=1, kind="epf", data=dict(place="City"))
    assert client.post(URL, command, format="json").status_code == 200
    assert not client.get(URL).json()["forms"]["epf"]["completed"]
    for op in ("submit", "verify", "join", "activate", "issue", "generate"):
        result = client.post(URL, dict(op=op, confirmed=True, revision=2, place="City"), format="json")
        assert 400 <= result.status_code < 500
