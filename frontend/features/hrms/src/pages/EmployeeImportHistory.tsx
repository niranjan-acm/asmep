import { DateControl } from "@platform/ui";
import { useEffect, useId, useRef, useState } from "react";
import { errorMessage } from "@platform/api-client";
import { useCancelImport, useImportDetail, useImportHistory } from "../api";
import { importHistoryFilters } from "../schemas/employeeImport";
import type { Named } from "../types";

interface Props {
  scope: string;
  initialBatch: string;
  companies: Named[];
  onClose: () => void;
}

const filters = { company_id: "", search: "", mode: "", status: "", date_from: "", date_to: "" };
const statuses = [
  "uploaded", "validating", "ready", "invalid", "processing", "completed", "failed", "cancelled",
];
const modes = ["create", "update", "upsert", "validate"];
const dateTime = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short" });

function Pager({ page, count, change }: {
  page: number; count: number; change: (page: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(count / 25));
  return (
    <footer>
      <button disabled={page <= 1} onClick={() => change(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button disabled={page >= pages} onClick={() => change(page + 1)}>Next</button>
    </footer>
  );
}

export function EmployeeImportHistory({ scope, initialBatch, companies, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const title = useId();
  const [id, setId] = useState(initialBatch);
  const [page, setPage] = useState(1);
  const [rowPage, setRowPage] = useState(1);
  const [query, setQuery] = useState(filters);
  const [draft, setDraft] = useState(filters);
  const [problem, setProblem] = useState("");
  const list = useImportHistory(scope, { ...query, page, page_size: 25 }, !id);
  const detail = useImportDetail(scope, id, rowPage);
  const cancel = useCancelImport();
  const data = detail.data;
  const batch = data?.batch;
  const active = id ? detail : list;

  useEffect(() => {
    const modal = dialog.current!;
    modal.showModal();
    return () => modal.close();
  }, []);

  function open(batchId: string) {
    setId(batchId);
    setRowPage(1);
    cancel.reset();
    dialog.current?.scrollTo(0, 0);
  }

  function options(key: "mode" | "status", label: string, choices: string[]) {
    return (
      <label>{label}
        <select value={draft[key]} onChange={(e) => setDraft({ ...draft, [key]: e.target.value })}>
          <option value="">All</option>
          {choices.map((value) => <option key={value} value={value}>{value}</option>)}
        </select>
      </label>
    );
  }

  return (
    <dialog className="emp-import emp-history" ref={dialog} aria-labelledby={title}
      onCancel={(e) => { e.preventDefault(); if (!cancel.isPending) onClose(); }}>
      <header>
        <h2 id={title}>{id ? "Batch details" : "Import history"}</h2>
        <div className="emp-template-actions">
          {id && <button disabled={cancel.isPending} onClick={() => open("")}>All batches</button>}
          <button disabled={active.isFetching || cancel.isPending}
            onClick={() => void active.refetch()}>Refresh</button>
          <button disabled={cancel.isPending} onClick={onClose}>Close</button>
        </div>
      </header>
      {!id && (
        <form onSubmit={(event) => {
          event.preventDefault();
          const checked = importHistoryFilters.safeParse(draft);
          if (!checked.success) {
            setProblem(checked.error.issues[0].message);
            return;
          }
          setProblem("");
          setPage(1);
          setQuery(checked.data);
        }}>
          <div className="emp-import-fields">
            <label>Batch number
              <input type="search" maxLength={40} value={draft.search}
                onChange={(e) => setDraft({ ...draft, search: e.target.value })} />
            </label>
            <label>Company
              <select value={draft.company_id}
                onChange={(e) => setDraft({ ...draft, company_id: e.target.value })}>
                <option value="">All companies</option>
                {companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
            {options("mode", "Mode", modes)}
            {options("status", "Status", statuses)}
            <label>From
              <DateControl type="date" value={draft.date_from}
                onChange={(e) => setDraft({ ...draft, date_from: e.target.value })} />
            </label>
            <label>To
              <DateControl type="date" value={draft.date_to}
                onChange={(e) => setDraft({ ...draft, date_to: e.target.value })} />
            </label>
          </div>
          {problem && <p role="alert">{problem}</p>}
          <footer>
            <button type="button" onClick={() => {
              setQuery(filters); setDraft(filters); setPage(1); setProblem("");
            }}>Reset</button>
            <button className="primary" type="submit">Apply filters</button>
          </footer>
        </form>
      )}
      {active.isFetching && <p role="status">Loading history…</p>}
      {active.isError && <p role="alert">{errorMessage(active.error)}</p>}
      {!id && list.data && !list.isError && (
        <>
          <div className="emp-import-report" tabIndex={0} role="region" aria-label="Your imports">
            <table>
              <thead><tr>
                <th>Batch number</th><th>Date</th><th>Mode</th><th>Status</th>
                <th>Total</th><th>Created</th><th>Updated</th><th>Skipped</th><th>Failed</th>
              </tr></thead>
              <tbody>
                {list.data.results.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <button type="button" className="emp-batch-link" onClick={() => open(item.id)}>
                        {item.batch_number}
                      </button>
                    </td>
                    <td>{dateTime.format(new Date(item.created_at))}</td>
                    <td>{item.mode}</td>
                    <td><span className="emp-import-status">{item.status}</span></td>
                    <td>{item.total}</td>
                    <td>{item.created}</td><td>{item.updated}</td><td>{item.skipped}</td>
                    <td>{item.failed}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!list.data.count && <p>No matching imports.</p>}
          <Pager page={page} count={list.data.count} change={setPage} />
        </>
      )}
      {id && data && batch && !detail.isError && (
        <>
          <p>
            {batch.batch_number} · <span className="emp-import-status">{batch.status}</span> · {batch.mode}
          </p>
          <p>{companies.find((c) => c.id === batch.company_id)?.name ?? "Company unavailable"}
            {" · "}{dateTime.format(new Date(batch.created_at))}</p>
          <dl>
            <div><dt>Total</dt><dd>{batch.total}</dd></div>
            <div><dt>Valid</dt><dd>{batch.valid}</dd></div>
            <div><dt>Invalid</dt><dd>{batch.invalid}</dd></div>
            <div><dt>Warning rows</dt><dd>{batch.warning_rows}</dd></div>
            <div><dt>Created</dt><dd>{batch.created}</dd></div>
            <div><dt>Updated</dt><dd>{batch.updated}</dd></div>
            <div><dt>Skipped</dt><dd>{batch.skipped}</dd></div>
            <div><dt>Failed</dt><dd>{batch.failed}</dd></div>
          </dl>
          {data.failure && <p role="alert">{data.failure.code} · {data.failure.message}</p>}
          {cancel.isError && <p role="alert">{errorMessage(cancel.error)}</p>}
          {["ready", "uploaded"].includes(batch.status) && !cancel.isSuccess && (
            <footer>
              <button disabled={cancel.isPending || detail.isFetching} onClick={() => {
                if (window.confirm("Cancel this import batch?")) {
                  cancel.mutate({ batch_id: id, company_id: batch.company_id });
                }
              }}>Cancel Import</button>
            </footer>
          )}
          {data.rows.count ? (
            <>
              <div className="emp-import-report" role="region" aria-label="Row results" tabIndex={0}>
                <table>
                  <thead><tr><th>Excel row</th><th>Action</th><th>Status</th></tr></thead>
                  <tbody>
                    {data.rows.results.map((row) => (
                      <tr key={row.row_number}>
                        <td>{row.row_number}</td><td>{row.action ?? "None"}</td>
                        <td>
                          <span className="emp-import-status">{row.status.replaceAll("_", " ")}</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pager page={rowPage} count={data.rows.count} change={setRowPage} />
            </>
          ) : <p>No row details were recorded for this batch.</p>}
        </>
      )}
    </dialog>
  );
}
