import json

from django.db import transaction

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.access import joining_rights
from modules.hrms.selectors import onboarding_profile as profile
from modules.hrms.selectors import onboarding_review as queries
from modules.hrms.selectors.onboarding_documents import checklist
from modules.hrms.selectors.onboarding_invitation import eligible
from modules.hrms.selectors.pre_onboarding import cases
from modules.hrms.services import appointment, employee_activation, offer_document, pre_onboarding, statutory_document
from modules.hrms.services import joining_confirmation as joining
from modules.hrms.services import onboarding_documents as docs
from modules.hrms.services import onboarding_statutory as statutory
from modules.hrms.services import onboarding_submission as submission

OPS = {
    "portal": {"attach", "form", "submit", "sign", "document", "print", "letter"},
    "joining-forms": {"configure", "print"},
    "document-verification": {"verify", "return", "review", "document", "print"},
    "joining-confirmation": {"join"},
    "appointment-letters": {"generate", "issue", "sign", "letter"},
    "employee-activation": {"activate", "letter"},
}


def detail(case, menu="portal", actor=None):
    if actor:
        queries.require(actor, menu)
    elif menu != "portal":
        raise DomainError("Restricted access.")
    r = queries.state(case)
    e = case.employee
    config = queries.settings_for(r)
    detail = dict(
        revision=r.revision,
        stage=r.stage,
        name=e.full_name,
        code=e.employee_code,
        expected=case.expected_joining,
        joined=r.joined_on,
        can_act=not actor or menu + ".approve" in joining_rights(actor),
    )
    if menu in ("portal", "joining-forms", "document-verification"):
        detail.update(
            config=config,
            summary=profile.summary(case),
            corrections=queries.corrections(case),
            declaration=submission.DECLARATION,
            forms=statutory.forms(case, r),
        )
        if actor:
            for form in detail["forms"].values():
                form.pop("data", None)
                if r.stage in ("editing", "returned"):
                    form["completed"] = False
        if r.acceptance_ciphertext:
            detail["proof"] = json.loads(profile.open_value(r.acceptance_ciphertext))
        if menu == "portal" or (menu == "document-verification" and r.stage not in ("editing", "returned")):
            detail["documents"] = checklist(case)
        if menu == "portal" or r.stage not in ("editing", "returned"):
            detail["profile"] = submission.reviewed_profile(case, r)
    if menu == "joining-confirmation":
        detail.update(
            choices=joining.choices(e),
            assignment={k: str(getattr(e, k + "_id") or "") for k in joining.LINKS},
            work_email=e.work_email,
        )
    if menu in ("portal", "appointment-letters", "employee-activation"):
        item = queries.latest_letter(case)
        if item and (actor or item.status in ("issued", "signed")):
            detail["letter"] = dict(
                reference=item.reference,
                status=item.status,
                revision=item.revision,
                previewed=bool(actor and item.previewed_by == actor.pk),
            )
    if actor:
        detail["history"] = queries.history(case)
        if menu == "appointment-letters":
            detail["revisions"] = list(
                m.AppointmentLetter.objects.filter(case=case)
                .order_by("-revision")
                .values("reference", "revision", "status", "issued_at")
            )
    return detail


def hr_case(actor, menu, pk, lock=False):
    queries.require(actor, menu)
    case = cases(actor).filter(pk=pk, status__in=["initiated", "activated"]).first()
    if not case:
        raise DomainError("Case unavailable.")
    if lock:
        app = pre_onboarding._lock(actor, case.application_id)
        case = m.OnboardingCase.objects.select_for_update().get(pk=pk)
        if case.status not in ("initiated", "activated"):
            raise DomainError("Case unavailable.")
        case.application = app
    return case


def download(case, r, actor, menu, cmd):
    op = cmd["op"]
    if op == "document":
        if actor and r.stage in ("editing", "returned"):
            raise DomainError("Wait for submission.")
        item = m.JoiningEvidence.objects.filter(case=case, pk=cmd.get("id")).first()
        if not item:
            raise DomainError("Document unavailable.")
        docs.audit(item, "download", actor)
        return item.extension, docs.decrypt(item.content)
    if op == "print":
        if actor:
            queries.require(actor, menu, "approve")
            if r.stage in ("editing", "returned"):
                raise DomainError("Wait for submission.")
        raw = statutory_document.word(case, r, cmd["kind"])
        docs.audit(r, "download_form", actor)
        return "pdf", offer_document.pdf(raw)
    item = queries.latest_letter(case)
    key = cmd["kind"]
    if (
        not item
        or key not in ("pdf", "word", "signed")
        or (not actor and (key == "word" or item.status not in ("issued", "signed")))
        or (menu == "employee-activation" and key != "signed")
        or not getattr(item, key)
    ):
        raise DomainError("Letter unavailable.")
    if actor and key == "pdf" and item.status == "draft" and menu + ".approve" in joining_rights(actor):
        item.previewed_by = actor.pk
        docs.persist(item, actor)
    docs.audit(item, "download", actor)
    return ("docx" if key == "word" else "pdf"), docs.decrypt(getattr(item, key))


@transaction.atomic
def execute(cmd, *, session=None, actor=None, menu="portal", pk=None):
    op = cmd["op"]
    if op not in OPS.get(menu, set()) or (menu == "portal") != (actor is None):
        raise DomainError("Action unavailable.")
    case = hr_case(actor, menu, pk, True) if actor else profile.current_case(session, lock=True)
    r = queries.state(case)
    if r.revision != cmd["revision"]:
        raise DomainError("This case changed. Refresh and review it again.")
    if op in ("letter", "print", "document"):
        return download(case, r, actor, menu, cmd)
    if actor:
        queries.require(actor, menu, "approve")
    if not eligible().filter(pk=case.pk, proposal_id=case.offer.proposal_id).exists():
        raise DomainError("This onboarding case is no longer eligible.")
    case.employee = m.Employee.objects.select_for_update().get(pk=case.employee_id)
    data = cmd["data"]
    result = {}
    if op == "attach":
        docs.attach(case=case, slot=cmd["slot"], code=cmd["code"], file=cmd.get("file"), source=cmd["source"])
    elif op == "form":
        statutory.save(case, r, cmd["kind"], data, cmd["confirmed"])
    elif op == "submit":
        submission.submit(case, r, cmd["place"], cmd["confirmed"])
    elif op == "configure" and r.stage == "editing":
        joining.configure(r, data)
    elif op == "review" and r.stage == "submitted":
        docs.review_file(
            actor=actor,
            case=case,
            pk=cmd.get("id"),
            approved=cmd["confirmed"],
            reason=cmd["reason"],
            original=cmd["original"],
        )
    elif op == "return" and r.stage == "submitted":
        submission.return_for_changes(case, r, actor, cmd["sections"], cmd["reason"])
    elif op == "verify" and r.stage == "submitted":
        submission.verify(case, r, actor, data)
    elif op == "join" and r.stage == "approved" and cmd["confirmed"]:
        joining.confirm(case, r, actor, data)
    elif op in ("generate", "issue", "sign"):
        appointment.change(case, r, actor, op, cmd.get("file"))
    elif op == "activate" and r.stage == "signed" and cmd["confirmed"]:
        result = employee_activation.activate(case, r, actor, cmd["username"])
    else:
        raise DomainError("Action unavailable at this stage. Check confirmations.")
    r.revision += 1
    docs.persist(r, actor)
    if actor:
        docs.persist(m.OnboardingHistory(case=case, event=op, actor_id=actor.pk), actor)
    return result
