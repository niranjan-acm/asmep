# Backend rules (see root AGENTS.md first)
Root owner controls apply first. This guide grants no permission to read, edit, run tests or delegate.
- Use kernel contracts for synchronous cross-module calls with IDs and plain data.
   Use kernel events for asynchronous work. Never import another business module, including
   its interfaces, directly or dynamically. Never add import-linter exceptions.
- Keep check_architecture.py and import-linter aligned when adding disciplines.
  Use contracts instead of computed imports. Cover new rules in test_check_architecture.py.
- Follow [Backend module contracts](../docs/ARCHITECTURE-CONTRACTS.md) for registration,
  tenant boundaries and owner runtime checks. Keep provider instances free of tenant data.
- Module layout: api/v1/{views,serializers,urls}.py, models/, services/, selectors/, events/{published,handlers}.py, interfaces.py, tasks.py, tests/.
- Copy `modules/pmg/` as the reference implementation of a feature (model -> service -> selector -> API -> tests).
- Services take keyword-only args, are `@transaction.atomic`, raise `DomainError` for rule violations.
- Tests: use fixtures `tenant`, `other_tenant`, `user` from `conftest.py`; always include a tenant-isolation test for new models.
- Serializers: for explicit related fields pass the MANAGER, never a queryset: `queryset=Employee.objects`
  (NOT `Employee.objects.all()`). The tenant-scoped queryset must be evaluated per request; a queryset built at
  import time is frozen empty and every lookup fails with "object does not exist".
- Role rules live in ONE place: `modules/hrms/access.py` (scope_team, scope_self, can_decide_for, can_act_for). Never re-implement them in views.
