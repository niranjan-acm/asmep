import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from kernel.accounts.models import AccessRole
from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.api.v1.serializers.onboarding_review import JoiningCommand
from modules.hrms.selectors.onboarding_documents import checklist
from modules.hrms.selectors.onboarding_review import state
from modules.hrms.services import appointment_document, offer_document, resume_parser
from modules.hrms.services.onboarding_auth import authenticate
from modules.hrms.services.onboarding_documents import attach
from modules.hrms.services.onboarding_review import execute
from modules.hrms.services.onboarding_validation import SECTIONS
from modules.hrms.tests.test_onboarding_documents_api import PNG
from modules.hrms.tests.test_onboarding_profile import setup_portal

pytestmark = pytest.mark.django_db


def test_submission_through_activation(world, settings, monkeypatch):
    case, token = setup_portal(world, settings, monkeypatch)
    with tenant_context(world.tenant.pk):
        portal = authenticate(token)

        def run(menu, op, **data):
            s = JoiningCommand(data=dict(op=op, revision=state(case).revision, **data))
            s.is_valid(raise_exception=True)
            if not menu:
                return execute(s.validated_data, session=portal)
            return execute(s.validated_data, actor=world.admin, menu=menu, pk=case.pk)

        run("joining-forms", "configure", data={"epf": "no", "esic": "no"})
        for key in SECTIONS:
            m.OnboardingSectionProgress.objects.update_or_create(
                case=case, section=key, defaults={"status": "completed"}
            )
        monkeypatch.setattr(resume_parser, "_pdf", lambda raw: "sample")
        for item in checklist(case):
            file = SimpleUploadedFile("sample.png", PNG)
            if item["key"] == "resume":
                file = SimpleUploadedFile("sample.pdf", b"mock pdf")
            attach(case=case, slot=item["key"], code=item["codes"][0], file=file, source="")
        run(None, "submit", confirmed=True, place="City")
        with pytest.raises(DomainError):
            run(None, "submit", confirmed=True, place="City")
        review = "document-verification"
        checks = dict(background=True, references=True, photos=True, declaration=True)
        with pytest.raises(DomainError):
            run(review, "verify", data=checks)
        photo = m.JoiningEvidence.objects.get(case=case, slot="photo")
        run(review, "review", id=str(photo.pk), reason="Replace photo")
        run(review, "return", sections=["documents"], reason="Replace photo")
        run(None, "attach", slot="photo", code="PHOTO", file=SimpleUploadedFile("new.png", PNG))
        run(None, "submit", confirmed=True, place="City")
        assert m.OnboardingSubmission.objects.filter(case=case).count() == 2
        for item in checklist(case):
            run(review, "review", id=str(item["versions"][0]["id"]), confirmed=True, original=True)
        run(review, "verify", data=checks)
        branch = m.Branch.objects.create(company=world.company, branch_code="BR", branch_name="Branch")
        grade = m.Grade.objects.create(company=world.company, grade_code="G", grade_name="Grade", grade_level=1)
        run(
            "joining-confirmation",
            "join",
            confirmed=True,
            data={
                "date": timezone.localdate().isoformat(),
                "work_email": "joining@example.invalid",
                "branch": str(branch.pk),
                "grade": str(grade.pk),
                "department": str(world.emp.department_id),
                "designation": str(world.emp.designation_id),
            },
        )
        monkeypatch.setattr(appointment_document, "word", lambda *args: b"mock word")
        monkeypatch.setattr(offer_document, "pdf", lambda raw: b"mock pdf")
        letters = "appointment-letters"
        run(letters, "generate")
        with pytest.raises(DomainError):
            run(letters, "issue")
        assert run(letters, "letter", kind="pdf") == ("pdf", b"mock pdf")
        run(letters, "issue")
        run(None, "sign", file=SimpleUploadedFile("signed.pdf", b"mock pdf"))
        AccessRole.objects.get_or_create(code="EMPLOYEE", defaults={"name": "Employee", "is_system": True})
        result = run("employee-activation", "activate", username="new.employee", confirmed=True)
        assert result["setup"]
        case.refresh_from_db()
        assert case.status == "activated" and case.employee.profile_status == "active"
        assert case.application.status == "hired" and not case.employee.user.has_usable_password()
        with pytest.raises(AuthenticationFailed):
            authenticate(token)
        with pytest.raises(DomainError):
            run("employee-activation", "activate", username="again", confirmed=True)
