"""Explicit portal field lists. No workforce permissions are inherited."""

import re
from datetime import date
from uuid import UUID

from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms import models as m

GROUPS = {
    "personal": (m.Employee, "first_name middle_name last_name date_of_birth gender phone"),
    "details": (m.EmployeePersonalDetails, "nationality blood_group marital_status wedding_anniversary"),
    "addresses": (
        m.EmployeeAddress,
        "address_type address_line_1 address_line_2 city state country postal_code telephone mobile personal_email",
    ),
    "emergency": (m.EmployeeEmergencyContact, "contact_name mobile address relationship"),
    "family": (m.EmployeeFamilyDetails, "relationship full_name occupation date_of_birth blood_group is_dependent"),
    "education": (
        m.EmployeeQualification,
        "qualification specialization institute_name institute_location from_year to_year grade percentage",
    ),
    "training": (m.EmployeeTraining, "organization program location from_date to_date conducted_by"),
    "experience": (
        m.EmployeeExperience,
        "organization_name location designation annual_ctc from_date to_date reason_for_leaving",
    ),
    "skills": (m.EmployeeSkill, "skill proficiency_level experience_years remarks"),
    "languages": (m.EmployeeLanguage, "language can_read can_write can_speak"),
    "bank": (m.BankDetail, "account_holder_name bank_name account_number ifsc_code branch account_type"),
    "kyc": (
        m.EmployeeStatutoryDetails,
        "pan aadhaar passport_number passport_issue passport_expiry passport_place "
        "licence_number licence_issue licence_expiry licence_place",
    ),
    "other": (
        m.EmployeeOtherInformation,
        "computer_proficiency special_training thesis_project additional_information hobbies_interests "
        "previously_applied previous_applied_position is_convicted "
        "conviction_details has_major_illness illness_details",
    ),
    "references": (m.EmployeeReference, "name address phone email designation organization"),
}
SECTIONS = {key: [key] for key in GROUPS if key not in ("details", "languages")}
SECTIONS["personal"].append("details")
SECTIONS["skills"].append("languages")
SINGLE = {"personal", "details", "bank", "kyc", "other"}
OPTIONAL = {"family", "training", "experience"}
MASTERS = {
    "relationship": (m.Relationship, "relationship_name"),
    "qualification": (m.Qualification, "qualification_name"),
    "language": (m.Language, "language_name"),
    "skill": (m.Skill, "skill_name"),
}
SECRET = {
    "account_number",
    "pan",
    "aadhaar",
    "passport_number",
    "licence_number",
    "conviction_details",
    "illness_details",
}
FLAGS = {
    "is_dependent",
    "can_read",
    "can_write",
    "can_speak",
    "previously_applied",
    "is_convicted",
    "has_major_illness",
}
REQUIRED = {
    "personal": "first_name date_of_birth gender phone",
    "details": "nationality marital_status",
    "addresses": "address_type address_line_1 city state country postal_code",
    "emergency": "contact_name mobile",
    "family": "relationship full_name",
    "education": "qualification institute_name to_year",
    "training": "organization program",
    "experience": "organization_name designation from_date",
    "skills": "skill",
    "languages": "language",
    "bank": "account_holder_name bank_name account_number ifsc_code account_type",
    "kyc": "",
    "other": "previously_applied is_convicted has_major_illness",
    "references": "name organization designation",
}


def check_history(group, row):
    today = timezone.localdate()
    fields = {"date_of_birth", "wedding_anniversary", "passport_issue", "licence_issue"}
    if group == "experience":
        fields.update(("from_date", "to_date"))
    for key in fields:
        if row.get(key):
            try:
                day = date.fromisoformat(row[key])
            except ValueError as exc:
                raise DomainError(f"Invalid {key.replace('_', ' ')}.") from exc
            if day > today:
                raise DomainError(f"{key.replace('_', ' ').capitalize()} cannot be in the future.")
    if group == "education" and row.get("to_year"):
        try:
            year = int(row["to_year"])
        except ValueError as exc:
            raise DomainError("Invalid completion year.") from exc
        if year > today.year:
            raise DomainError("Completion year cannot be in the future.")


def check_shape(section, data):
    if section not in SECTIONS or not isinstance(data, dict) or set(data) != set(SECTIONS[section]):
        raise DomainError("Unexpected section or group.")
    for group, rows in data.items():
        if not isinstance(rows, list) or len(rows) > 50 or (group in SINGLE and len(rows) != 1):
            raise DomainError("Invalid number of entries.")
        if group == "addresses" and len(rows) != 2:
            raise DomainError("Include both address forms.")
        allowed = set(GROUPS[group][1].split()) | {"id"}
        seen = set()
        for row in rows:
            if not isinstance(row, dict) or row.keys() - allowed:
                raise DomainError("Unexpected or protected field.")
            for key, value in row.items():
                if not isinstance(value, str) or len(value) > 4000 or "\x00" in value:
                    raise DomainError("Invalid field value.")
                row[key] = value.strip()
            check_history(group, row)
            if group == "addresses" and row.get("address_type") not in ("present", "permanent"):
                raise DomainError("Invalid address type.")
            pk = row.get("id")
            if pk:
                try:
                    if str(UUID(pk)) != pk or pk in seen:
                        raise ValueError
                except ValueError as exc:
                    raise DomainError("Invalid or duplicate row.") from exc
                seen.add(pk)


def validate_row(group, row):
    for key in REQUIRED[group].split():
        if not row.get(key):
            raise DomainError(f"Complete {key.replace('_', ' ')} in {group}.")
    if any(row.get(k, "") not in ("", "yes", "no") for k in FLAGS):
        raise DomainError("Choose Yes or No.")
    for key in ("phone", "mobile"):
        if row.get(key) and (
            sum(c.isdigit() for c in row[key]) < 7 or not re.fullmatch(r"\+?[\d ()-]{7,24}", row[key])
        ):
            raise DomainError("Enter a valid phone number.")
    check_history(group, row)
    if group == "details" and row["marital_status"].lower() not in {
        "single",
        "married",
        "divorced",
        "widowed",
        "other",
    }:
        raise DomainError("Choose a marital status.")
    if group == "languages" and not any(row.get(k) == "yes" for k in ("can_read", "can_write", "can_speak")):
        raise DomainError("Select at least one ability for each language.")
    if group == "references" and not (row.get("email") or row.get("phone")):
        raise DomainError("Provide a phone or email for each reference.")
    if group == "bank":
        if not re.fullmatch(r"[A-Za-z0-9]{5,34}", row["account_number"]) or not re.fullmatch(
            r"[A-Z]{4}0[A-Z0-9]{6}", row["ifsc_code"].upper()
        ):
            raise DomainError("Check account number and IFSC.")
        row["ifsc_code"] = row["ifsc_code"].upper()
    if group == "other":
        for flag, key in (
            ("previously_applied", "previous_applied_position"),
            ("is_convicted", "conviction_details"),
            ("has_major_illness", "illness_details"),
        ):
            if row[flag] == "yes" and not row.get(key):
                raise DomainError(f"Complete {key.replace('_', ' ')}.")
            if row[flag] == "no":
                row[key] = ""
    if group == "kyc":
        # Mandatory identity fields depend on the tenant document catalogue.
        if row.get("pan") and not re.fullmatch("[A-Z]{5}[0-9]{4}[A-Z]", row["pan"].upper()):
            raise DomainError("Check PAN format.")
        if row.get("aadhaar") and not re.fullmatch("[0-9]{12}", row["aadhaar"]):
            raise DomainError("Enter 12 Aadhaar digits.")
        for doc in ("passport", "licence"):
            values = [row.get(doc + "_" + k, "") for k in ("number", "issue", "expiry", "place")]
            if any(values):
                try:
                    if not all(values) or date.fromisoformat(values[1]) >= date.fromisoformat(values[2]):
                        raise ValueError
                except ValueError as exc:
                    raise DomainError(f"Complete {doc} details with valid dates.") from exc


def validate(section, data, skip):
    if skip and section not in OPTIONAL:
        raise DomainError("This section cannot be skipped.")
    for group, rows in data.items():
        if skip and rows:
            raise DomainError("Review existing entries before marking this section not applicable.")
        if not skip and not rows and group != "skills":
            raise DomainError("Add an entry to continue.")
        for row in rows:
            validate_row(group, row)
    if section == "addresses" and sorted(r.get("address_type", "") for r in data[section]) != ["permanent", "present"]:
        raise DomainError("Enter one present and one permanent address.")
    if section == "references":
        refs = data[section]
        if len({r["name"].casefold() for r in refs}) < 2:
            raise DomainError("Provide two different professional references.")
