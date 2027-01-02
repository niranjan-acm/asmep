from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.services.attendance_import import import_punches


@pytest.mark.django_db
def test_import_replay(world):
    book = Workbook()
    book.active.append(["employee_code", "timestamp"])
    book.active.append(["E1", "2025-02-03T09:00"])
    data = BytesIO()
    book.save(data)

    def run(raw):
        return import_punches(
            actor=world.hr.user, company=world.company, upload=SimpleUploadedFile("punches.xlsx", raw)
        )

    with tenant_context(world.tenant.pk):
        assert run(data.getvalue())["created"] == 1
        assert run(data.getvalue())["duplicates"] == 1
        with pytest.raises(DomainError):
            run(b"invalid")
