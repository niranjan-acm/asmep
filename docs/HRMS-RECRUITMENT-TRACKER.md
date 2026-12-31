# Recruitment and onboarding delivery tracker

## Current scope, 31 December 2026

Offers are REC-006C. Earlier REC-007 references to offers are historical.
REC-007 now covers candidate conversion and pre-onboarding. REC-007A-1 reviewed the
checklist, ESI Form 1 and EPF Form 2. REC-007A-2 reviewed Form 11. REC-007C-K is
implemented locally. The owner demonstrated a draft case and a reserved opening.
REC-008 adds restricted login, local invitation preview, SMTP delivery, session
revocation and the My Onboarding parent menu. The owner showed the restricted dashboard.
Migration status, tests, schema and remaining access checks still need confirmation.
REC-009A mapped the four-page information form and updated the 16 sidebar entries.
REC-009B through K adds 12 restricted profile sections, encrypted drafts and progress.
REC-010 through REC-014 are implemented locally. Run the [owner checks](HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-010-through-rec-014)
including REC-009 before operational use.
The owner confirmed CTC finalization and demonstrated revised offer acceptance and
checks. Preserve signed documents. Verify production readiness separately.


## ASMEP-REC-006C | Offer letters

Local implementation includes migration 0021, draft and issue, Word and PDF output, revision
history, signed acceptance, verification gates and the Offers route. Rollout is pending.
See [owner verification](HRMS-PHASE-4-RECRUITMENT.md#owner-verification-for-rec-006c).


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
| REC-005 | Applications and interviews | Local implementation added. Verify roles, panel isolation, retries and schedule conflicts using [owner checks](HRMS-PHASE-4-RECRUITMENT.md#rec-005-owner-verification). |
| REC-006 | Selection, CTC and offers | Review all three calculation modes, signed documents, revisions and protected access. |
| REC-007 | Conversion and pre-onboarding | Owner demonstrated draft conversion and reservation. Confirm migration, schema, tests and release behavior. |
| REC-008 | Invitation | Local implementation. Verify expiry, resend, access boundaries and revocation with the [owner checks](HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-008). |
| REC-009 | Employee information | Implemented locally. Migration 0024, database tests, API contract and browser checks pending. |
| REC-010 | Joining documents | Local implementation, owner checks pending. Track conditional evidence, originals and reminders. |
| REC-011 | EPF Form and ESIC Form | Local implementation, owner checks pending. Collect shared Form 11 and Form 2 fields once in one EPF Form. Use ESIC Form for ESI Form 1. |
| REC-012 | Verification | Local implementation, owner checks pending. Review evidence, request corrections and complete final checks after submission. |
| REC-013 | Joining and appointment | Local implementation, owner checks pending. Confirm joining and issue the approved appointment document. |
| REC-014 | Activation | Local implementation, owner checks pending. Reuse employee approval and activation rules. |
| Legacy REC-011 | Reports and release checks | Reconcile legacy records, verify role boundaries, regression, API schema and staging acceptance. |

## Handoff

- REC-002 owner reported migration 0015, 26 passing tests, both typechecks and a UI check.
- REC-003 owner reported 40 passing tests, a skipped PostgreSQL concurrency test, both
  typechecks, navigation dry-run and UI review. Confirm deployment and schema separately.
- REC-004 added profile revisions, manual entry, local extraction, review, master matching,
  duplicate checks, submission and private resume versions. Owner reported 54 tests passed,
  one PostgreSQL skip, no pending HRMS migrations and both typechecks passed. Confirm UI and contract.
- REC-005A-K includes stage tracking, panel scheduling, feedback, HR decisions and invitation
  history. Delivery is manual. Runtime, migration 0018, navigation, role checks, OpenAPI,
  generated client, typechecks and browser verification remain with the owner.
- Before enabling expanded hiring, verify closed and full vacancy rejection, draft-only conversion,
  tenant isolation and no premature leave allocation on the existing hire route.
- For each implementation batch record service and API tests, owner-run database checks, UI evidence
  and remaining risks. Keep migration execution and source control with the owner.
- Phase 3 follow-up remains tracked in the [import guide](HRMS-EMPLOYEE-IMPORT.md#remaining-checks).
