"""Protect legacy account numbers. Never reverse encrypted data to plaintext."""

import os

from django.db import migrations


def protect(apps, schema_editor):
    from cryptography.fernet import Fernet

    alias = schema_editor.connection.alias
    banks = apps.get_model("hrms", "BankDetail")._base_manager.using(alias)
    docs = apps.get_model("hrms", "EmployeeDocument")._base_manager.using(alias)
    legacy = banks.exclude(account_number="")
    if legacy.exists():
        key = os.environ.get("HRMS_PRIVATE_KEY")
        if not key:
            raise RuntimeError("Set HRMS_PRIVATE_KEY before migrating bank accounts.")
        cipher = Fernet(key.encode("ascii"))
        for bank in legacy.iterator(chunk_size=200):
            raw = bank.account_number.encode()
            token = cipher.encrypt(raw)
            if cipher.decrypt(token) != raw:
                raise RuntimeError("Bank data verification failed.")
            banks.filter(pk=bank.pk).update(
                account_number_ciphertext=token.decode("ascii"),
                account_number_last4=bank.account_number[-4:],
                account_number="",
                is_primary=True,
            )
    docs.filter(is_verified=True).update(verification_status="verified")


class Migration(migrations.Migration):
    dependencies = [("hrms", "0011_employee_records_group_two")]
    operations = [migrations.RunPython(protect)]
