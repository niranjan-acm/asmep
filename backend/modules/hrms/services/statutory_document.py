from kernel.common.exceptions import DomainError
from modules.hrms.selectors.onboarding_review import settings_for
from modules.hrms.services.appointment_document import output, render
from modules.hrms.services.onboarding_statutory import forms
from modules.hrms.services.onboarding_submission import reviewed_profile
from modules.hrms.services.onboarding_validation import MASTERS


def word(case, review, name):
    kind = {"epf_form_11": "epf", "epf_form_2": "epf", "esic_form": "esic"}.get(name)
    item = forms(case, review).get(kind)
    if not item or item["required"] != "yes" or not item["completed"]:
        raise DomainError("Complete this form first.")
    doc = render(
        name,
        dict(
            company=case.employee.company.name,
            candidate=case.employee.full_name,
            code=case.employee.employee_code,
            joined=review.joined_on or case.expected_joining,
            reference=f"V{item['version']}",
            employer=settings_for(review)[kind + "_code"],
        ),
    )
    profile = reviewed_profile(case, review, private=True)

    def group(label, row):
        doc.add_heading(label, 2)
        table = doc.add_table(rows=0, cols=2)
        table.style = "Table Grid"
        for key, value in row.items():
            if value:
                if key in MASTERS:
                    model, field = MASTERS[key]
                    value = model.objects.filter(pk=value).values_list(field, flat=True).first() or ""
                a, b = table.add_row().cells
                a.text = key.replace("_", " ").capitalize()
                b.text = str(value)

    for key in ("personal", "details", "addresses"):
        for row in profile[key]:
            group(key.title(), row)
    data = dict(item["data"])
    rows = data.pop("rows")
    if name == "epf_form_11":
        for key in ("bank", "kyc"):
            group(key.upper(), profile[key][0])
        data = {k: v for k, v in data.items() if not k.startswith("eps_")}
    else:
        if kind == "epf":
            data = {k: v for k, v in data.items() if k.startswith("eps_") or k in ("father_or_spouse", "place")}
            for row in profile["family"]:
                group("EPS family", row)
        for row in rows:
            group("EPF nominee" if kind == "epf" else "Insured family", row)
    group("Declaration details", data)
    doc.add_paragraph("Employee signature __________________    Date __________")
    doc.add_paragraph("Employer certification and seal __________________    Date __________")
    if kind == "esic":
        doc.add_heading("Temporary identity details", 2)
        doc.add_paragraph("Affix photograph here. Employer attestation __________________")
    return output(doc)
