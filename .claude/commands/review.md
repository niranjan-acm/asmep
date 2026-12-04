---
description: Review current changes against the architecture rules
---
Review `git diff` against the "Architecture rules" in AGENTS.md. Check: tenant scoping, audit + outbox usage,
layering (no logic in views), module boundaries, migrations safety, missing tests, OpenAPI schema regenerated.
Report findings as: BLOCKER / SHOULD FIX / NIT, with file:line. Do not modify files.
