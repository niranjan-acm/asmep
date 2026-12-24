# Recruitment and onboarding delivery tracker

24 December 2026 | [Phase 4 design and decisions](HRMS-PHASE-4-RECRUITMENT.md)

REC-001 through REC-001D cover source inspection, workflows, document review, field mapping,
parser feasibility and planning. REC-002 has owner-reported migration, test and UI results.
REC-003 has owner-reported UI and regression results. REC-004A through REC-004J have local
implementation and test coverage awaiting [owner verification](HRMS-PHASE-4-RECRUITMENT.md#rec-004-owner-verification).

| Task | Scope | Acceptance check |
| --- | --- | --- |
| REC-002 | Recruitment masters | Models, migration 0015, APIs, explicit seeds, tests and web definitions added. See handoff below. |
| REC-003 | Manual vacancy management | Local implementation added. Verify lifecycle, self-scope visibility and concurrent hiring using the [owner checks](HRMS-PHASE-4-RECRUITMENT.md#rec-003-owner-verification). |
| REC-004A | Candidate identity | Multiple applications can share one candidate without exposing another tenant. |
| REC-004B | Manual entry | HR can enter a candidate without a resume. |
| REC-004C | Private upload | Reject disallowed or oversized files and unauthorized downloads. |
| REC-004D | Text extraction | Test PDF, DOCX, malformed and scanned files. No OCR. |
| REC-004E | Resume parsing | Return structured suggestions with missing or uncertain values flagged. |
| REC-004F | Editable auto-fill | Preserve HR corrections and allow manual fallback. |
| REC-004G | Master matching | Resolve permitted qualifications and skills. Flag ambiguous labels. |
| REC-004H | Duplicate review | Detect likely matches without auto-merging. Reject a repeat application to the same vacancy. |
| REC-004I | Draft and submit | Parsing creates no candidate. HR reviews before save or submit. |
| REC-004J | Resume preview and versions | Retain the version used for each application and protect file access. |
| REC-005 | Applications and interviews | Track decisions, assigned panels and additional rounds. Verify invite retries and feedback access. |
| REC-006 | Selection and CTC | Reconcile both workbook options with Finance before enabling calculations. |
| REC-007 | Offers and checks | Verify original format, versioning, acceptance, withdrawal and required checks. |
| REC-008 | Employee conversion | Enforce capacity under concurrency, prevent repeat hires, preserve internal identity and create new profiles as drafts. |
| REC-009 | Joining and employee forms | Protect files and preserve submitted forms. Test pending reminders and required evidence. |
| REC-010 | Appointment and completion | Verify approved terms, sign-off and completion gates. |
| REC-011 | Reports and release checks | Reconcile legacy records, verify role boundaries, regression, API schema and staging acceptance. |

## Handoff

- REC-002 owner reported migration 0015, 26 passing tests, both typechecks and a UI check.
- REC-003 owner reported 40 passing tests, a skipped PostgreSQL concurrency test, both
  typechecks, navigation dry-run and UI review. Confirm deployment and schema separately.
- REC-004 added profile revisions, manual entry, local extraction, review, master matching,
  duplicate checks, submission and private resume versions. Ruff checks passed. Owner migration,
  runtime tests, OpenAPI, client generation, typechecks and browser checks remain pending.
- Before enabling expanded hiring, verify closed and full vacancy rejection, draft-only conversion,
  tenant isolation and no premature leave allocation on the existing hire route.
- For each implementation batch record service and API tests, owner-run database checks, UI evidence
  and remaining risks. Keep migration execution and source control with the owner.
- Phase 3 follow-up remains tracked in the [import guide](HRMS-EMPLOYEE-IMPORT.md#remaining-checks).
