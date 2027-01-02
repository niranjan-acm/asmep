# Module implementation tracker

Evidence combines earlier approved source reviews with the DOC-008 file
inventory. A listed test or migration file does not prove execution.

| Module | Source evidence | Next acceptance question |
|---|---|---|
| Kernel | Common, tenancy, accounts, events and audit model files. [RBAC](GLOBAL-RBAC.md) checks assigned scope and actions. | Are permissions, tenant boundaries and audit events consistent for each new workflow? |
| HRMS | [Phase tracker](HRMS-IMPLEMENTATION-TRACKER.md), numbered migration files through 0034 and [dashboard](DASHBOARD-INTEGRATION.md). | Which outstanding owner checks have passed since FIX-001? |
| PMG | Project model, creation, project masters, project API and list UI. Migration files 0001 and 0002. Project tests cover creation, isolation, API and outbox. | Verify project-scoped access and master links. Agree work breakdown, scheduling and progress requirements. |
| Procurement | Earlier review found an empty URL list, registration smoke test and heading-only feature. Only initializer files appeared under models and migrations. | Select a first workflow, such as vendor review or requisition approval, with role and audit requirements. |
| Engineering | Shared registry, list endpoint and tests for Architecture, Electrical, Mechanical, Plumbing and Structural. UI was heading-only. | Confirm Mechanical navigation and the first shared drawing or revision workflow. Keep disciplines configuration-driven. |
| AI | [Service guide](ai-agents.md) covers project listing through Django. | Confirm denied access, empty data and chat response handling. |

## Navigation baseline

UI-001C found 13 of 14 PMG, 16 of 16 Procurement and 21 of 21 Engineering
static children without direct destinations. HRMS had 19 of 67 before the
report alias correction. These are historical route counts. Recheck active
assignment menus before treating a feature as missing.

See the [roadmap](PROJECT-ROADMAP.md) and [test checklist](TESTING-CHECKLIST.md).
