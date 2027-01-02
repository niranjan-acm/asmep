import json

from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms import models as m
from modules.hrms.access import joining_rights
from modules.hrms.selectors.onboarding_profile import open_value
from modules.hrms.selectors.pre_onboarding import cases


def require(actor, menu, verb="view"):
    if menu + "." + verb not in joining_rights(actor):
        raise PermissionDeniedError("Joining access denied.")


def state(case):
    return m.JoiningReview.objects.filter(case=case).first() or m.JoiningReview(case=case, tenant_id=case.tenant_id)


def settings_for(review):
    return json.loads(open_value(review.settings_ciphertext) or "{}")


def corrections(case):
    return {
        row.section: open_value(row.reason_ciphertext)
        for row in m.OnboardingCorrection.objects.filter(submission__case=case, resolved_at=None)
    }


def editable(case, section):
    status = state(case).stage
    if status == "editing" or (status == "returned" and section in corrections(case)):
        return
    if status == "returned" and section == "documents":
        from modules.hrms.selectors.onboarding_documents import ready

        if not ready(case):
            return
    raise DomainError("This section is locked for review.")


def queue(actor, menu):
    require(actor, menu)
    rows = cases(actor).filter(status__in=["initiated", "activated"])
    states = dict(m.JoiningReview.objects.filter(case__in=rows).values_list("case_id", "stage"))
    return [
        dict(
            id=r.pk,
            name=r.employee.full_name,
            code=r.employee.employee_code,
            company=r.employee.company.name,
            stage=states.get(r.pk, "editing"),
            expected=r.expected_joining,
        )
        for r in rows
    ]


def latest_letter(case):
    return m.AppointmentLetter.objects.filter(case=case).order_by("-revision").first()


def history(case):
    return list(
        m.OnboardingHistory.objects.filter(case=case).order_by("-created_at").values("event", "created_at")[:40]
    )
