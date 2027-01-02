# Project roadmap

Proposed order for owner review. Each execution scope requires its own
approved plan. No work is scheduled by this document.

| Priority | Work | Completion evidence |
|---|---|---|
| 1 | HRMS-QA-001 and UI-006F-E | Owner regression results, Finance comparisons, browser checks and scoped dashboard actions recorded in the [checklist](TESTING-CHECKLIST.md). |
| 2 | Dashboard gaps | Verify interview fields, correction-only users and security data sources. Distinguish missing data from measured zero. |
| 3 | Navigation and UI-007/008 | Decide Headcount, Management Reports, Geo-fencing and Mechanical destinations. Verify forms, tables, keyboard use and mobile screens. |
| 4 | PMG, Procurement and Engineering | Agree workflows and acceptance criteria in the [module tracker](MODULE-IMPLEMENTATION-TRACKER.md) before expanding features. |
| 5 | AI service | Verify read-only chat behavior and decide future capabilities with the owner. |

## Decisions to preserve

- UI-004 remains on hold. Preserve UI-005B partial rollback and the current sidebar.
- Performance management and additional shift features are deferred.
- Resolve departure monitoring, D08 and payment reconciliation before rollout.
- For new API work, plan schema generation, generated client refresh and owner
  handoff. Review kernel dependencies first. Propose scaffolding for new modules.

Update [status](PROJECT-STATUS.md) and [memory](memory/README.md) with actual
outcomes and verification limits within approved documentation scope.
