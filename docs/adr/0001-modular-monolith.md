# ADR 0001: Modular monolith (Django) + separate AI service
Status: accepted

Context: 3-person team, 8 related products sharing identity, projects, files and approvals.
Decision: one Django codebase with strict module boundaries (import-linter), one React shell with
lazy-loaded feature packages, and a separate FastAPI AI service.
Consequences: simple deploys and debugging now; modules can be extracted later because they own
their data and communicate through interfaces.py and domain events.
