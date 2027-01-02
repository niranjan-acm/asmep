from decimal import Decimal
from io import BytesIO
from pathlib import Path

from django.utils import timezone
from docxtpl import DocxTemplate
from jinja2 import Environment, StrictUndefined

from modules.hrms.services.offer_document import amounts

ROOT = Path(__file__).resolve().parents[1] / "templates/hrms"


def render(name, context):
    doc = DocxTemplate(ROOT / (name + ".docx"))
    doc.render(context, jinja_env=Environment(undefined=StrictUndefined, autoescape=True))
    return doc


def output(doc):
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()


def salary(data, bonus):
    row = dict(data)
    row["net_salary"] = Decimal(row["gross"]) - sum(
        Decimal(row[k]) for k in ("employee_pf", "employee_esi", "professional_tax", "estimated_tds")
    )
    return amounts(row, bonus)


def word(case, review, reference):
    context = dict(case.offer.snapshot)
    bonus = Decimal(context["bonus"])
    snapshot = case.proposal.snapshot
    context.update(
        reference=reference,
        code=case.employee.employee_code,
        candidate=case.employee.full_name,
        company=case.employee.company.name,
        designation=case.employee.designation.name,
        today=timezone.localdate().strftime("%d-%m-%Y"),
        joined=review.joined_on.strftime("%d-%m-%Y"),
        offer_date=case.offer.offer_date.strftime("%d-%m-%Y"),
        monthly=salary(snapshot["monthly"], bonus),
        yearly=salary(snapshot["annual"], bonus * 12),
    )
    return output(render("appointment_letter", context))
