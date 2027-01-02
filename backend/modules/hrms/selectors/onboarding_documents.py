from modules.hrms import models as m


def slots(case):
    employee = case.employee
    result = {}

    def add(key, label, codes, original=False):
        result[key] = dict(key=key, label=label, codes=codes.split(), original=original)

    add("age", "Age proof", "BIRTH VOTER_ID DRIVING_LICENCE")
    add("address", "Address proof", "VOTER_ID DRIVING_LICENCE")
    add("aadhaar", "Aadhaar", "AADHAAR")
    add("pan", "PAN card", "PAN")
    add("bank", "Bank proof", "CHEQUE PASSBOOK")
    for row in m.EmployeeQualification.objects.filter(employee=employee, is_active=True):
        label = row.institute_name + " · " + str(row.to_year or "")
        add(
            "certificate-" + str(row.pk),
            "Certificate · " + label,
            "CERT_10 CERT_12 DIPLOMA GRAD POST_GRAD ADDITIONAL_CERT",
        )
        add("marks-" + str(row.pk), "Mark sheet · " + label, "MARKSHEET")
    for row in m.EmployeeTraining.objects.filter(employee=employee, is_active=True):
        add("training-" + str(row.pk), "Training · " + row.program, "PROF_CERT ADDITIONAL_CERT")
    employers = list(m.EmployeeExperience.objects.filter(employee=employee, is_active=True))
    if employers:
        add("pay1", "Latest salary slip or salary certificate", "SALARY_SLIP SALARY_CERT", True)
        for index in (2, 3):
            add("pay" + str(index), f"Previous salary slip {index}", "SALARY_SLIP", True)
        for row in employers:
            add("release-" + str(row.pk), "Relieving letter · " + row.organization_name, "RELIEVING", True)
    add("photo", "Passport photo · bring four physical copies", "PHOTO")
    add("resume", "Updated resume", "RESUME")
    add("signature", "Signature for declaration", "SIGNATURE")
    return result


def evidence(case):
    result = {}
    for row in m.JoiningEvidence.objects.filter(case=case).defer("content").order_by("-version"):
        result.setdefault(row.slot, []).append(row)
    return result


def checklist(case):
    from modules.hrms.selectors.onboarding_profile import open_value

    files = evidence(case)
    result = []
    for key, item in slots(case).items():
        if key in ("pay2", "pay3") and files.get("pay1") and files["pay1"][0].code == "SALARY_CERT":
            continue
        versions = files.get(key, [])
        current = versions[0] if versions else None
        item["versions"] = [
            dict(
                id=r.pk,
                extension=r.extension,
                version=r.version,
                code=r.code,
                status=r.status,
                original_seen=r.original_seen,
                reason=open_value(r.reason),
            )
            for r in versions
        ]
        item["status"] = current.status if current else "missing"
        result.append(item)
    return result


def ready(case, *, verified=False):
    allowed = {"verified"} if verified else {"verified", "pending"}
    return all(item["status"] in allowed for item in checklist(case))
