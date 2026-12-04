Follow the rules in AGENTS.md at the repository root. Summary:
- Django modular monolith in `backend/` (shared code in `kernel/`, features in `modules/<name>/`).
- Modules never import each other; use `interfaces.py` or domain events. Layers: api -> services/selectors -> models.
- All business models inherit `TenantOwnedModel`; all business views start with `TenantScopedMixin`.
- Services call `record_audit()` and `publish()`. Never edit applied migrations or generated files.
- Before finishing run `make check`.
