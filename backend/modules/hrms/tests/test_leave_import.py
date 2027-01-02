from datetime import date

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.services.leave_import import import_sheet


@pytest.mark.django_db
def test_invalid_workbook(world):
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        import_sheet(
            actor=world.hr.user,
            company=world.company,
            day=date(2025, 1, 1),
            upload=SimpleUploadedFile("invalid.xlsx", b"bad"),
        )
