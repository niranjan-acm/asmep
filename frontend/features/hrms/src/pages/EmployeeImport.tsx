import { useEffect, useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { ApiError, errorMessage } from "@platform/api-client";
import {
  useCancelImport, useConfirmImport, useEmployeeImportPreview, useEmployeeTemplateDownload,
} from "../api";
import { employeeImportFile, employeeImportSchema } from "../schemas/employeeImport";
import type { EmployeeImportIssue, EmployeeImportPreview, Named } from "../types";

interface Props {
  companies: Named[];
  initialCompany: string;
  onHistory: (batchId: string) => void;
  onClose: () => void;
}

function Issues({ title, items }: { title: string; items: EmployeeImportIssue[] }) {
  if (!items.length) return null;
  return (
    <div className="emp-import-report" role="region" aria-label={title} tabIndex={0}>
      <table>
        <caption>{title}</caption>
        <thead>
          <tr>
            <th scope="col">Row</th>
            <th scope="col">Field</th>
            <th scope="col">Code</th>
            <th scope="col">Message</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item, index) => (
            <tr key={index}>
              <td>{item.row_number}</td><td>{item.field}</td>
              <td>{item.code}</td><td>{item.message}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Preview({ result }: { result: EmployeeImportPreview }) {
  const s = result.summary;
  const stats = [
    ["Total rows", s.total_rows], ["Valid", s.valid_rows],
    ["Invalid", s.invalid_rows], ["Errors", s.total_errors],
    ["Proposed creates", s.proposed_creates], ["Proposed updates", s.proposed_updates],
    ["Skipped", s.skipped_rows], ["Warnings", s.total_warnings],
  ] as const;
  return (
    <section aria-label="Validation results">
      <p role="status">
        {s.total_errors
          ? `Correct ${s.total_errors} errors in ${s.invalid_rows} rows and validate again.`
          : result.mode === "validate"
            ? "Validation passed in validate-only mode."
            : result.can_confirm ? "Validation passed." : "Import is blocked."}
        {" "}No employee records were saved.
      </p>
      <dl>
        {stats.map(([label, value]) => (
          <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
        ))}
      </dl>
      <Issues title="Errors" items={result.errors} />
      <Issues title="Warnings" items={result.warnings} />
    </section>
  );
}

function newPreviewKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  return Array.from(bytes, (b, i) =>
    ([4, 6, 8, 10].includes(i) ? "-" : "") + b.toString(16).padStart(2, "0")
  ).join("");
}

export function EmployeeImport({ companies, initialCompany, onClose, onHistory }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const title = useId();
  const [companyId, setCompanyId] = useState(initialCompany);
  const [mode, setMode] = useState("create");
  const [file, setFile] = useState<File>();
  const [problem, setProblem] = useState("");
  const preview = useEmployeeImportPreview();
  const download = useEmployeeTemplateDownload();
  const confirm = useConfirmImport();
  const cancel = useCancelImport();
  const [review, setReview] = useState(false);
  const previewKey = useRef("");
  const submitting = useRef(false);
  const busy = preview.isPending || confirm.isPending || cancel.isPending;
  const batch = preview.data;
  const company = companies.find((item) => item.id === companyId);
  const ready = batch?.batch_status === "ready" && !!batch.batch_id;
  const eligible = ready && batch?.can_confirm && batch.mode === mode && mode !== "validate"
    && !batch.summary.total_errors && !batch.summary.invalid_rows && !!company && !!file;
  const outcome = confirm.data;
  const requestError = confirm.error ?? cancel.error;
  const finished = !!outcome || cancel.isSuccess || !!requestError;

  useEffect(() => {
    const modal = dialog.current!;
    modal.showModal();
    return () => modal.close();
  }, []);

  function clearResult() {
    previewKey.current = "";
    setReview(false);
    preview.reset();
    setProblem("");
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || download.isPending || review || finished || submitting.current) return;
    const input = employeeImportSchema.safeParse({ companyId, mode, file });
    if (!input.success) {
      setProblem(input.error.issues[0].message);
      return;
    }
    setProblem("");
    if (!previewKey.current || preview.isSuccess) previewKey.current = newPreviewKey();
    submitting.current = true;
    preview.mutate({ ...input.data, key: previewKey.current }, {
      onSettled: () => { submitting.current = false; },
    });
  }

  function act(kind: "cancel" | "confirm") {
    if (!ready || !batch || busy || finished || submitting.current || download.isPending) return;
    if (kind === "confirm" && (!review || !eligible || !file)) return;
    submitting.current = true;
    const options = { onSettled: () => { submitting.current = false; } };
    if (kind === "cancel") {
      cancel.mutate({ batch_id: batch.batch_id, company_id: companyId }, options);
    } else if (file) {
      confirm.mutate({ batchId: batch.batch_id, companyId, mode: batch.mode, file }, options);
    }
  }

  return (
    <dialog
      className="emp-import"
      ref={dialog}
      aria-labelledby={title}
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onClose();
      }}
    >
      <header>
        <h2 id={title}>
          {finished ? "Import result" : review ? "Confirm employee import" : "Import employees"}
        </h2>
        <button type="button" disabled={busy} aria-label="Close import" onClick={onClose}>×</button>
      </header>
      <form
        hidden={review || finished}
        onSubmit={submit}
        onReset={() => {
          clearResult();
          download.reset();
          setCompanyId(initialCompany);
          setMode("create");
          setFile(undefined);
        }}
      >
        <fieldset className="emp-import-fields" disabled={busy || download.isPending}>
          <label>
            Company
            <select required value={companyId} onChange={(e) => {
              clearResult();
              download.reset();
              setCompanyId(e.target.value);
            }}>
              <option value="">Select company</option>
              {companies.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
          <label>
            Import mode
            <select value={mode} onChange={(e) => {
              clearResult();
              setMode(e.target.value);
            }}>
              <option value="create">Create only</option>
              <option value="update">Update only</option>
              <option value="upsert">Create and update</option>
              <option value="validate">Validate only</option>
            </select>
          </label>
          <label>
            Excel workbook
            <input type="file" required accept=".xlsx" onChange={(e) => {
              clearResult();
              const selected = e.target.files?.[0];
              const checked = employeeImportFile.safeParse(selected);
              setFile(checked.success ? checked.data : undefined);
              if (selected && !checked.success) {
                setProblem(checked.error.issues[0].message);
                e.target.value = "";
              }
            }} />
            <small>.xlsx only · Up to 5 MiB and 1,000 employees</small>
          </label>
        </fieldset>
        <p>Validation does not save employee records.</p>
        {problem && <p role="alert">{problem}</p>}
        {download.isError && (
          <p role="alert">Template download failed. {errorMessage(download.error)}</p>
        )}
        {preview.isError && <p role="alert">{errorMessage(preview.error)}</p>}
        <footer>
          <button
            className="emp-import-download"
            type="button"
            disabled={!companyId || busy || download.isPending}
            aria-busy={download.isPending}
            onClick={() => download.mutate(companyId)}
          >
            {download.isPending ? "Downloading…" : "Download Template"}
          </button>
          <button type="button" disabled={busy} onClick={onClose}>Close</button>
          <button type="reset" disabled={busy || download.isPending}>Reset</button>
          <button
            className="primary"
            type="submit"
            disabled={busy || download.isPending || !companyId || !file}
          >
            {preview.isPending ? "Validating…" : batch ? "Validate again" : "Validate Excel"}
          </button>
        </footer>
      </form>
      {batch && !finished && !review && (
        <>
          <Preview result={batch} />
          {ready && (
            <footer>
              <button disabled={busy || download.isPending} onClick={() => act("cancel")}>
                {cancel.isPending ? "Cancelling…" : "Cancel Import"}
              </button>
              <button className="primary" disabled={!eligible || busy || download.isPending}
                onClick={() => { setReview(true); dialog.current?.scrollTo(0, 0); }}>
                Confirm Import
              </button>
            </footer>
          )}
        </>
      )}
      {batch && review && !finished && (
        <section aria-live="polite">
          <p>{company?.name} · {batch.batch_number}</p>
          <p>{file?.name}</p>
          <dl>
            <div><dt>Total rows</dt><dd>{batch.summary.total_rows}</dd></div>
            <div><dt>New employees</dt><dd>{batch.summary.proposed_creates}</dd></div>
            <div><dt>Updates</dt><dd>{batch.summary.proposed_updates}</dd></div>
            <div><dt>Warnings</dt><dd>{batch.summary.total_warnings}</dd></div>
          </dl>
          <p>This will save employee records and apply reporting manager changes.</p>
          {confirm.isPending && <progress aria-label="Importing employees" />}
          <footer>
            <button disabled={busy} onClick={() => setReview(false)}>Back</button>
            <button className="primary" disabled={!eligible || busy} onClick={() => act("confirm")}>
              {confirm.isPending ? "Importing…" : "Confirm & Import"}
            </button>
          </footer>
        </section>
      )}
      {batch && finished && (
        <section aria-live="polite">
          <p>{batch.batch_number}</p>
          {cancel.isSuccess && <p>Import cancelled.</p>}
          {requestError && (
            <p role="alert">
              {requestError instanceof ApiError && requestError.status < 500
                ? errorMessage(requestError)
                : "The server outcome is unknown. Check batch history before trying again."}
            </p>
          )}
          {outcome && (
            <>
              <p>{outcome.status === "completed" ? "Import completed."
                : "Import failed. Employee changes were rolled back."}</p>
              <dl>
                <div><dt>Created</dt><dd>{outcome.created}</dd></div>
                <div><dt>Updated</dt><dd>{outcome.updated}</dd></div>
                <div><dt>Skipped</dt><dd>{outcome.skipped}</dd></div>
                <div><dt>Failed</dt><dd>{outcome.failed}</dd></div>
              </dl>
            </>
          )}
          <footer>
            <button onClick={() => onHistory(batch.batch_id)}>View Details</button>
            <button className="primary" onClick={onClose}>Done</button>
          </footer>
        </section>
      )}
    </dialog>
  );
}
