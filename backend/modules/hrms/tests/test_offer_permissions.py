import pytest
from django.core.exceptions import PermissionDenied

from kernel.tenancy.context import tenant_context
from modules.hrms.models import OfferLetter
from modules.hrms.selectors.offer import letters
from modules.hrms.services import offer_document, offer_service
from modules.hrms.tests.test_offer_management import candidate


@pytest.mark.django_db
def test_offer_tenant_and_employee_isolation(world, other_tenant, client_for, monkeypatch):
    monkeypatch.setattr(offer_document, "pdf", lambda _: b"%PDF-1.4\n%%EOF")
    with tenant_context(world.tenant.pk):
        item = offer_service.draft(actor=world.admin, **candidate(world))
        with pytest.raises(PermissionDenied):
            letters(world.emp.user)
    with tenant_context(other_tenant.pk):
        assert not OfferLetter.objects.filter(pk=item.pk).exists()
        with pytest.raises(PermissionDenied):
            letters(world.admin)
    assert client_for(world.emp.user).get(f"/api/v1/hrms/offers/{item.pk}/file/pdf/").status_code == 403
