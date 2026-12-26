"""Render a trusted, company-neutral template once per offer revision."""

import subprocess
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from docxtpl import DocxTemplate
from jinja2 import Environment, StrictUndefined

from kernel.common.exceptions import DomainError

TEMPLATE = Path(__file__).resolve().parents[1] / "templates/hrms/offers/offer_letter.docx"


def amounts(values, bonus):
    data = {key: Decimal(value) for key, value in values.items()}
    if bonus < 0 or bonus > data["flexi"]:
        raise DomainError("Monthly bonus must fit within the finalized flexi allowance.")
    data["bonus"] = bonus
    data["flexi"] -= bonus
    data["benefits"] = data["employer_pf"] + data["employer_esi"] + data["gratuity"]
    total = sum(data[k] for k in ("gross", "benefits", "reimbursement", "variable_pay", "rounding_adjustment"))
    if total != data["total_ctc"]:
        raise DomainError("The annexure does not reconcile with the finalized CTC.")
    return {k: f"{v:,.2f}" for k, v in data.items()}


def word(offer):
    context = dict(offer.snapshot)
    bonus = Decimal(context["bonus"])
    salary = offer.proposal.snapshot
    context.update(
        reference=offer.reference,
        monthly=amounts(salary["monthly"], bonus),
        yearly=amounts(salary["annual"], bonus * 12),
    )
    context["annual"] = context["yearly"]["total_ctc"]
    for key in ("offer_date", "deadline", "joining"):
        context[key] = getattr(offer, key).strftime("%d %B %Y")
    template = DocxTemplate(TEMPLATE)
    template.render(context, jinja_env=Environment(undefined=StrictUndefined, autoescape=True))
    stream = BytesIO()
    template.save(stream)
    return stream.getvalue()


def pdf(content):
    try:
        with TemporaryDirectory(prefix="hrms-offer-") as folder:
            root = Path(folder)
            source = root / "letter.docx"
            source.write_bytes(content)
            subprocess.run(
                [
                    "libreoffice",
                    "-env:UserInstallation=" + (root / "profile").as_uri(),
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    folder,
                    str(source),
                ],
                check=True,
                timeout=45,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            result = source.with_suffix(".pdf").read_bytes()
            if result.startswith(b"%PDF-"):
                return result
    except (OSError, subprocess.SubprocessError) as exc:
        raise DomainError("PDF conversion failed. Check LibreOffice and try again.") from exc
    raise DomainError("PDF conversion returned an invalid document.")
