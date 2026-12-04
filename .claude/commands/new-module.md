---
description: Scaffold a new backend business module and wire it in
argument-hint: <module_name>
---
Create a new module named `$ARGUMENTS`.
1. Run `make module name=$ARGUMENTS` (do not hand-create folders).
2. Ask me for the core entities if not obvious, then model them with `TenantOwnedModel`, following `modules/pmg/` exactly (model, service, selector, API, tests incl. tenant isolation).
3. `python manage.py makemigrations $ARGUMENTS`, `make schema`, then `make check`.
4. Summarize what you created and which events/interfaces it exposes.
