import json
from datetime import date
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.selectors.onboarding_profile import open_value
from modules.hrms.selectors.onboarding_review import editable, settings_for
from modules.hrms.services.onboarding_documents import persist, resolve
from modules.hrms.services.onboarding_profile import seal

FIELDS = {
    "epf": "father_or_spouse previous_epf previous_eps uan previous_pf_account exit_date "
    "scheme_certificate ppo international_worker country passport passport_from passport_until "
    "eps_nominee eps_relationship eps_birth_date eps_address place",
    "esic": "father_or_spouse insurance_number previous_employer previous_employer_code "
    "branch_office dispensary nominee relationship nominee_address place",
}
ROWS = {
    "epf": "name relationship address birth_date share_percent guardian guardian_address",
    "esic": "name relationship birth_date lives_with_employee town state dispensary",
}
FLAGS = {"previous_epf", "previous_eps", "international_worker", "lives_with_employee"}


def latest(case, kind):
    return m.JoiningForm.objects.filter(case=case, kind=kind).order_by("-version").first()


def forms(case, review):
    config = settings_for(review)
    result = {}
    for kind, fields in FIELDS.items():
        item = latest(case, kind)
        result[kind] = dict(
            required=config.get(kind),
            fields=fields.split(),
            columns=ROWS[kind].split(),
            version=item.version if item else 0,
            completed=bool(item and item.completed),
            data=json.loads(open_value(item.payload)) if item else {},
        )
    return result


def need(data, names):
    for key in names.split():
        if not data.get(key):
            raise DomainError("Provide " + key.replace("_", " ") + ".")


def clean(data, fields):
    if not isinstance(data, dict) or set(data) - set(fields.split()):
        raise DomainError("Unknown form fields.")
    result = {}
    for key, value in data.items():
        if not isinstance(value, str) or len(value) > 300 or any(ord(c) < 32 for c in value):
            raise DomainError("Use plain text up to 300 characters.")
        value = value.strip()
        if key in FLAGS and value not in ("", "yes", "no"):
            raise DomainError("Select yes or no.")
        if value and (key.endswith("_date") or key in ("passport_from", "passport_until")):
            try:
                when = date.fromisoformat(value)
            except ValueError as exc:
                raise DomainError("Check the date.") from exc
            if key != "passport_until" and when > timezone.localdate():
                raise DomainError("Future date is invalid.")
            value = when.isoformat()
        result[key] = value
    return result


def validate(kind, data, rows):
    need(data, "father_or_spouse place")
    if kind == "esic":
        if data.get("insurance_number") and not data["insurance_number"].isdigit():
            raise DomainError("Check the insurance number.")
        need(data, "branch_office dispensary nominee relationship nominee_address")
        for row in rows:
            need(row, "name relationship birth_date lives_with_employee town state")
        return
    need(data, "previous_epf previous_eps international_worker")
    if "yes" in (data["previous_epf"], data["previous_eps"]):
        need(data, "uan previous_pf_account exit_date")
    if data["international_worker"] == "yes":
        need(data, "country passport passport_from passport_until")
        if data["passport_until"] <= data["passport_from"]:
            raise DomainError("Check passport validity.")
    if data.get("uan") and not (len(data["uan"]) == 12 and data["uan"].isascii() and data["uan"].isdigit()):
        raise DomainError("Check the 12-digit UAN.")
    if data.get("eps_nominee"):
        need(data, "eps_relationship eps_birth_date eps_address")
    total = Decimal(0)
    now = timezone.localdate()
    for row in rows:
        need(row, "name relationship address birth_date share_percent")
        born = date.fromisoformat(row["birth_date"])
        if now.year - born.year - ((now.month, now.day) < (born.month, born.day)) < 18:
            need(row, "guardian guardian_address")
        try:
            share = Decimal(row["share_percent"])
            if not share.is_finite() or not 0 < share <= 100 or share.as_tuple().exponent < -2:
                raise InvalidOperation
        except InvalidOperation as exc:
            raise DomainError("Invalid nominee share.") from exc
        total += share
    if total != 100:
        raise DomainError("EPF nominee shares must total 100%.")


def save(case, review, kind, data, complete):
    if kind not in FIELDS or settings_for(review).get(kind) != "yes":
        raise DomainError("Form unavailable.")
    editable(case, kind)
    data = dict(data)
    rows = data.pop("rows", [])
    if not isinstance(rows, list) or len(rows) > 25:
        raise DomainError("Check family or nominee rows.")
    rows = [clean(row, ROWS[kind]) for row in rows]
    data = clean(data, FIELDS[kind])
    if complete:
        validate(kind, data, rows)
        resolve(case, kind)
    item = latest(case, kind)
    persist(
        m.JoiningForm(
            case=case,
            kind=kind,
            version=item.version + 1 if item else 1,
            payload=seal(json.dumps(dict(data, rows=rows))),
            completed=complete,
        )
    )
