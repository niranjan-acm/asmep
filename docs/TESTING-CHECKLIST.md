# Testing and acceptance checklist

## Evidence already recorded

| Checkpoint | Evidence | Limit |
|---|---|---|
| Exit rollout | Owner reported 140 Exit and 842 HRMS passes, migration 0034, navigation preview, schema and client refresh. | Predates subsequent fixes. |
| FIX-001 | Owner reported 196 focused and 846 HRMS passes, four skips and 110 warnings. | Does not cover FIX-002 onward. |
| FIX-005 | HRMS lint and format checks passed for 362 files. | Static checks only. |
| UI-006F-D | Web TypeScript passed. | No visual, API or mutation verification. |

## Owner verification

Use an isolated approved environment. The owner handles database operations
and database-backed tests. Do not infer permission from this checklist.

### HRMS and Finance

- [ ] Repeat focused Exit, Leave and Payroll checks and the full HRMS suite.
  Account for PostgreSQL lock and Poppler skips and test signing key warnings.
- [ ] Compare payroll with equivalent mid-month departures. Confirm closed
  zero-net slips, leave claims, comp-off ledger, overtime, deductions and loans.
- [ ] Exercise partial payments, stale snapshots, duplicate references, void
  versus match races, replacement and preservation of matched records.
- [ ] Verify withdrawal cutoff, late decisions, direct report reassignment,
  revoked scheduler rights, local midnight, repeat execution and denied access.
- [ ] Confirm D08, Finance sign-off, document delivery and payment exports
  across month boundaries in PDF and Excel.

### Dashboards and navigation

- [ ] Compare employee, manager, HR, Finance and Global views across assignments
  and companies. Verify role switching clears stale data and denied actions fail.
- [ ] Check punch direction against device events, repeated clicks, self-approval,
  returned leave, stage changes and correction-only grants.
- [ ] Verify weekly denominators, year-end holidays, celebration privacy,
  payroll cutoff and interview links. Check unavailable and empty responses.
- [ ] Compare role counts for multiple scopes, expired, future, revoked and
  inactive grants. Test the seven-day boundary and unavailable security metrics.
- [ ] Exercise mobile layout, keyboard focus, search, sidebar collapse, new tabs,
  back navigation, shared destinations and unreadable or clipped labels.

### Other modules

- [ ] Verify PMG isolation, audit and outbox delivery. Confirm discipline
  registry coverage and Procurement availability against the [tracker](MODULE-IMPLEMENTATION-TRACKER.md).
- [ ] Check AI health, missing bearer header, unauthorized project access,
  empty results and non-project fallback.

Record task, date, environment, owner or agent, scope, result, skips, warnings
and unresolved risks in the [worklog](memory/WORKLOG.md). Exclude secrets
and personal records. See [project status](PROJECT-STATUS.md).
