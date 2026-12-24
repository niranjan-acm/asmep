# Employee Excel import

Phase 3 Group 4 | ASMEP-EMP-041 through 044 | 24 December 2026

## Prepare a workbook

1. In Employee Master, select the target company and download its template.
   The Import Excel dialog also offers Download Template.
2. Use the original .xlsx file, up to 5 MiB. Keep all three sheets, their names,
   column order and headers. Keep template version 1.0 as text in Instructions B2.
3. Enter up to 1,000 employees on Employee Master, starting at Excel row 2.
   Leave Instructions and Master Data unchanged. Avoid formulas, macros and external links.
4. Use the company's current dropdown labels. If a reference is missing, ask HR
   to check it and download a fresh template. Editing Master Data cannot grant access.

### Employee Master columns in order

| Columns | Fields | Rules |
| --- | --- | --- |
| A | Employee Code * | Required text, up to 32 characters. Preserve leading zeros. |
| B, C, D | First Name *, Middle Name, Last Name * | First and last required. Up to 100 characters per field. |
| E | Joining Date * | Required Excel date or valid DD-MM-YYYY text. |
| F | Company * | Required. Match the company selected in the dialog. |
| G, H, I | Branch, Department, Designation | Optional dropdowns. |
| J, K | Location, Grade | Optional. Check location against the selected branch. |
| L, M, N | Employment Type, Employee Status, Shift | Optional dropdowns. |
| O | Reporting Manager Code | Optional text, up to 32 characters. |

Text is trimmed before validation. Keep bracketed codes in dropdown labels.
Use an eligible manager in the same company or a valid employee in the workbook.
The manager may appear later in the file. Self-reporting and cycles are rejected.
A blank manager on update preserves the current assignment.

Only supply the fields above. Keep credentials, bank details and declarations out of the file.

## Preview and execute

Select the company, mode and workbook in Import Excel, then choose Validate Excel.
Preview records a batch and leaves employee records unchanged.

| UI mode | Employee code already exists | New code |
| --- | --- | --- |
| Validate Only | Check and skip | Check and skip |
| Create Only | Reject | Propose creation |
| Update Only | Propose update | Reject |
| Create And Update (upsert) | Propose update | Propose creation |

Review counts before confirming. Proposed updates count matching employees.
Execution skips unchanged records. Validate Only ends after validation.
For a valid write batch, choose Cancel Import to abandon it or Confirm Import to
review the company, file and counts. Confirm & Import saves the changes.
Use the same workbook for confirmation. Revalidate after editing it.

## Correct errors

Use the Excel row number, field and error code. One row can have multiple errors.
Any invalid row blocks the entire batch, including valid proposed creates.

| Code | Correction |
| --- | --- |
| ROW_001 | Fill in the required field. |
| ROW_002 | Check the field type or date format. |
| MST_001 | Select an active reference from the current template. |
| DUP_001 | Resolve every occurrence of the repeated code in the file. |
| DUP_003 | Check the existing employee before choosing an update mode. |
| DUP_004 | Verify the code and company before proposing a new employee. |
| MGR_001 | Check the manager code and availability. |
| MGR_002 | Choose a different employee as manager. |
| MGR_005 | Correct the rejected manager row and revalidate dependents. |

## History and recovery

Use Import History to filter by batch number, company, mode, status or dates.
Open a batch to compare totals and individual row outcomes. Cancelled batches
cannot be confirmed. Invalid batches can show zero execution failures because
validation stopped the write. After a connection error, check history before retrying.

Access is scoped to the actor and company. Confirmation checks ownership,
permissions and workbook identity. Replay protection prevents repeat execution.
The service applies changes, reconciles counts and finalizes within a transaction.
A write, count or completion failure rolls back the employee changes before the
service records a failed outcome. Permission errors propagate. Batch audit events
use summary metadata. Keep personal records and raw workbook contents out of tickets.

## Verification record

Owner UI results on 24 December 2026. Counts refer to separate runs.

| Scenario | Observed result |
| --- | --- |
| Validate Only | 32 valid, 32 skipped |
| Create Only | 32 created, directory count rose from 5 to 37 |
| Repeat Create Only | 32 invalid, existing employee conflicts |
| Update Only, unchanged | 32 skipped |
| Update Only, modified | 5 updated, 27 skipped |
| Create And Update | 3 created, 3 updated, 29 skipped, directory count later showed 40 |
| Invalid workbook, Create Only | 12 errors in 12 rows, 3 valid, no employees saved |
| Cancel Update Only | 35 valid, cancelled in history, zero creates and updates |

The owner reported 60 passing tests in a focused backend run with 44 JWT key-length
warnings. The later inventory identified 135 top-level test functions across 20
import test files. Parameterization changes the collected count. The inventory
does not establish a full regression pass.

### Full import regression | ASMEP-EMP-044K-4

The owner reported 257 passed, 54 warnings in 36.61 seconds for the employee
import suite. No failures or errors were reported. The warnings came from JWT
encoding and decoding in API tests. PyJWT reported a 9-byte HMAC key against
a recommended minimum of 32 bytes for SHA256. Production settings were not checked.

### Remaining checks

- [ ] Review the test signing-key configuration separately.
- [ ] Check the manager assigned to a newly created employee by another new row,
      all invalid-workbook error codes and individual changed fields.
- [ ] Confirm the frontend typecheck exit status. The shared output showed no errors.
- [ ] When visual review resumes, scroll validation, history and detail tables.
      Check sticky headers, batch links, badges and narrow dialogs.
- [ ] Owner to verify migration 0014 and prerequisites in the target environment
      before rollout. Legacy reconciliation and staging sign-off remain open.

See the [Phase 3 rollout notes](HRMS-PHASE-3-EMPLOYEE.md).
