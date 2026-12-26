from decimal import Decimal
from io import BytesIO
from types import SimpleNamespace

import pytest
from docx import Document

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import CTCProposal
from modules.hrms.services.offer_document import amounts, word
from modules.hrms.tests.test_offer_management import candidate


@pytest.mark.django_db
def test_annexure(world):
    with tenant_context(world.tenant.pk):
        data = candidate(world)
        proposal = CTCProposal.objects.get(pk=data["proposal"])
        data.update(candidate="Test & Person", company="Company", bonus="500")
        item = SimpleNamespace(
            snapshot=data,
            reference="DEMO/0001",
            proposal=proposal,
            joining=data["joining"],
            deadline=data["deadline"],
            offer_date=data["offer_date"],
        )
        document = Document(BytesIO(word(item)))
        table = document.tables[0]
        assert table.cell(2, 2).text == "Test & Person"
        assert table.cell(23, 3).text == "303,972.00"
        assert table.cell(12, 2).text == "500.00"
        assert table.cell(13, 2).text == "1,650.00"
        with pytest.raises(DomainError):
            amounts(proposal.snapshot["monthly"], Decimal("99999"))
