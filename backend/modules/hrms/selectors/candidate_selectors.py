from django.db.models import Q

from modules.hrms.models import Candidate, Language, Qualification, RecruitmentSource, Skill


def candidates(params):
    rows = Candidate.objects.order_by("-updated_at", "pk")
    if term := params.get("search", "").strip():
        rows = rows.filter(
            Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
            | Q(email__icontains=term)
            | Q(phone__icontains=term)
            | Q(current_company__icontains=term)
        )
    if params.get("status") in ("draft", "submitted"):
        rows = rows.filter(submitted=params["status"] == "submitted")
    return rows


def duplicates(email="", phone="", exclude=None):
    condition = Q(pk__in=[])
    if email:
        condition |= Q(email__iexact=email.strip())
    if phone:
        condition |= Q(phone=phone) | Q(alternate_phone=phone)
    return Candidate.objects.filter(condition).exclude(pk=exclude).order_by("pk")


def choices():
    return {
        key: [{"id": str(row.pk), "name": getattr(row, label)} for row in model.objects.filter(is_active=True)]
        for key, model, label in (
            ("qualification", Qualification, "qualification_name"),
            ("skills", Skill, "skill_name"),
            ("languages", Language, "language_name"),
            ("source", RecruitmentSource, "source_name"),
        )
    }
