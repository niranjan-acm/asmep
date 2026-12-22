import { displayTimestamp, displayDate } from "@platform/ui";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch, errorMessage } from "@platform/api-client";
import { useAuth } from "@platform/auth";
import {
  MasterLayout,
  MasterTable,
  MasterPagination,
  MasterSummary,
  ConfirmDialog,
} from "@platform/ui/src/MasterControls";
import { ActionMenu } from "../components/ActionMenu";
import type { Navigation } from "../components/RoleSwitcher";
import { MasterForm } from "./MasterForm";
import {
  api,
  byResource,
  fieldsFor,
  columnKeys,
  isLink,
  display,
  type Master,
  type Row,
} from "../config/masters";
import styles from "../styles/global.css?inline";

async function loadRows(key: string, signal: AbortSignal) {
  const rows: Row[] = [];
  for (let page = 1; ; page++) {
    const result = await apiFetch<{ results: Row[]; next: string | null }>(
      api(key) + "?page_size=200&page=" + page,
      { signal },
    );
    rows.push(...result.results);
    if (!result.next) return rows;
  }
}
export default function MasterPage() {
  const { me } = useAuth();
  const assignment = me?.active_assignment_id;
  const { resource = "companies" } = useParams();
  const master = byResource.get(resource);
  const nav = useQuery({
    queryKey: ["navigation", assignment],
    enabled: !!assignment,
    queryFn: ({ signal }) => apiFetch<Navigation>("/api/access/navigation/", { signal }),
  });
  const core = nav.data?.modules
    .find((m) => m.code === "HRMS")
    ?.menus.find((m) => m.menuCode === "core-master-setup");
  const index = master ? core?.subMenuCodes?.indexOf(master[2]) : -1;
  const id = index !== undefined && index >= 0 ? core?.subMenuIds[index] : undefined;
  const rights = id ? nav.data?.actions[id] || [] : [];
  if (nav.isLoading) return <p>Loading access...</p>;
  if (!master || !assignment || !me?.permissions.manage_hr || !rights.includes("view"))
    return <p>This master is unavailable for the active role.</p>;
  return (
    <Directory
      key={assignment + resource}
      master={master}
      rights={rights}
      assignment={assignment}
    />
  );
}
type Event = { action: string; actor: string; created_at: string; fields: string[] };
type Mode = "View" | "Edit" | "Add" | "Audit History";
function AuditHistory({ url }: { url: string }) {
  const log = useQuery({
    queryKey: ["master-history", url],
    queryFn: ({ signal }) => apiFetch<Event[]>(url, { signal }),
  });
  return log.error ? (
    <p role="alert">{errorMessage(log.error)}</p>
  ) : !log.data ? (
    <p>Loading history...</p>
  ) : !log.data.length ? (
    <p>No history recorded.</p>
  ) : (
    <>
      {log.data.map((e, i) => (
        <div className="audit-row" key={i}>
          <strong>
            {e.action} · {e.actor}
          </strong>
          <p className="muted">{displayTimestamp(String(e.created_at))}</p>
          {e.fields.join(", ")}
        </div>
      ))}
    </>
  );
}
function Directory({
  master,
  rights,
  assignment,
}: {
  master: Master;
  rights: string[];
  assignment: string;
}) {
  const [, resource, , title, code, name] = master;
  const client = useQueryClient();
  const fields = fieldsFor(master);
  const path = api(resource);
  const [search, find] = useState(""),
    [status, filter] = useState(""),
    [company, select] = useState("");
  const [sort, order] = useState(name as string),
    [asc, direction] = useState(true);
  const [page, go] = useState(1),
    [size, resize] = useState(10);
  const [form, open] = useState<{ mode: Mode; row?: Row }>();
  const [dirty, mark] = useState(false);
  const [confirmation, ask] = useState<{ message: string; run: () => void }>();
  const row = form?.row;
  const list = useQuery({
    queryKey: ["masters", assignment, resource],
    queryFn: async ({ signal }) => {
      const rows = await loadRows(resource, signal);
      const links: Record<string, Row[]> = { [resource]: rows };
      const missing: string[] = [];
      await Promise.all(
        [...new Set(fields.filter(isLink).map((f) => f.type))]
          .filter((k) => k !== resource)
          .map(async (k) => {
            try {
              links[k] = await loadRows(k, signal);
            } catch (e) {
              if (signal.aborted) throw e;
              missing.push(k);
            }
          }),
      );
      return { rows, links, missing };
    },
  });
  const update = useMutation({
    mutationFn: ({ id, data }: { id?: string; data: Record<string, unknown> }) =>
      apiFetch<Row>(path + (id ? id + "/" : ""), { method: id ? "PATCH" : "POST", json: data }),
    onSuccess: async () => {
      open(undefined);
      mark(false);
      await client.invalidateQueries({
        predicate: (q) =>
          ["masters", "master-history", "hrms", "global", "my-roles", "pmg"].includes(
            String(q.queryKey[0]),
          ),
      });
    },
  });
  const busy = update.isPending;
  const links = list.data?.links || {};
  const headers = [code, name, ...(columnKeys[resource] || ["description"]), "is_active"];
  const field = (key: string) => fields.find((f) => f.key === key);
  function cell(item: Row, key: string) {
    const value = item[key];
    if (typeof value === "boolean")
      return key === "is_active" ? (value ? "Active" : "Inactive") : value ? "Yes" : "No";
    if (!value && value !== 0) return "-";
    const definition = field(key);
    if (definition && isLink(definition)) {
      const record = links[definition.type]?.find((r) => r.id === value);
      return record ? display(record, definition.type) : "Unavailable";
    }
    return definition?.type === "date" ? displayDate(String(value)) : String(value);
  }
  const matching = (list.data?.rows || []).filter(
    (r) =>
      (!company || r.company === company || r.company_id === company) &&
      headers.some((k) => cell(r, k).toLowerCase().includes(search.toLowerCase().trim())),
  );
  const rows = matching
    .filter((r) => !status || r.is_active === (status === "Active"))
    .sort(
      (a, b) =>
        cell(a, sort).localeCompare(cell(b, sort), undefined, { numeric: true }) * (asc ? 1 : -1),
    );
  const current = Math.min(page, Math.max(1, Math.ceil(rows.length / size)));
  function show(mode?: Mode, item?: Row) {
    mark(false);
    update.reset();
    open(mode ? { mode, row: item } : undefined);
  }
  function close() {
    if (dirty) ask({ message: "Discard unsaved changes?", run: () => show() });
    else show();
  }
  function actions(item: Row) {
    const items = [{ label: "View Details", run: () => show("View", item) }];
    if (rights.includes("edit"))
      items.push({ label: "Edit " + title, run: () => show("Edit", item) });
    const label = item.is_active ? "Deactivate" : "Activate";
    if (rights.includes(item.is_active ? "delete" : "edit"))
      items.push({
        label,
        run: () =>
          ask({
            message: label + " " + item[name] + "?",
            run: () => update.mutate({ id: item.id, data: { is_active: !item.is_active } }),
          }),
      });
    items.push({ label: "Audit History", run: () => show("Audit History", item) });
    return items;
  }
  return (
    <MasterLayout
      title={
        form
          ? form.mode === "Audit History"
            ? "Audit History · " + row?.[name]
            : form.mode + " " + title
          : title + " Master"
      }
      tools={
        form ? (
          <button disabled={busy} onClick={close}>
            Back
          </button>
        ) : (
          <>
            <Link className="btn" to="/">
              Back
            </Link>
            {rights.includes("add") && (
              <button
                className="btn-primary"
                disabled={busy || !list.data}
                onClick={() => show("Add")}
              >
                + Add {title}
              </button>
            )}
          </>
        )
      }
    >
      <style>{styles}</style>
      {confirmation && (
        <ConfirmDialog
          message={confirmation.message}
          onClose={(ok) => {
            ask(undefined);
            if (ok) confirmation.run();
          }}
        />
      )}
      {update.error && <p role="alert">{errorMessage(update.error)}</p>}
      {update.isSuccess && <p role="status">{title} saved.</p>}
      {!!list.data?.missing.length && (
        <p role="alert">
          Some choices are unavailable. Check access to {list.data.missing.join(", ")}.
        </p>
      )}
      {form?.mode === "Audit History" && row ? (
        <AuditHistory url={path + row.id + "/history/"} />
      ) : form ? (
        <MasterForm
          {...{ master, row, links, busy, close }}
          dirty={mark}
          view={form.mode === "View"}
          save={(data) => update.mutate({ id: row?.id, data })}
        />
      ) : list.isPending ? (
        <p>Loading records...</p>
      ) : list.error ? (
        <p role="alert">
          {errorMessage(list.error)} <button onClick={() => list.refetch()}>Retry</button>
        </p>
      ) : (
        <>
          <div className="gbar">
            <label>
              Search
              <input
                type="search"
                placeholder="Search records"
                value={search}
                onChange={(e) => {
                  find(e.target.value);
                  go(1);
                }}
              />
            </label>
            {resource !== "companies" && links.companies && (
              <label>
                Company
                <select
                  value={company}
                  onChange={(e) => {
                    select(e.target.value);
                    go(1);
                  }}
                >
                  <option value="">All companies</option>
                  {links.companies.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Status
              <select
                value={status}
                onChange={(e) => {
                  filter(e.target.value);
                  go(1);
                }}
              >
                <option value="">All statuses</option>
                <option>Active</option>
                <option>Inactive</option>
              </select>
            </label>
            <button onClick={() => list.refetch()}>Refresh</button>
          </div>
          <MasterSummary
            total={matching.length}
            active={matching.filter((r) => r.is_active).length}
          />
          {rows.length ? (
            <MasterTable
              headers={headers
                .map((k) => (k === "is_active" ? "Status" : field(k)?.label || k))
                .concat("Action")}
              onSort={(i) => {
                const key = headers[i];
                if (key) {
                  direction(sort === key ? !asc : true);
                  order(key);
                  go(1);
                }
              }}
              sorted={headers.indexOf(sort)}
              ascending={asc}
            >
              {rows.slice((current - 1) * size, current * size).map((r) => (
                <tr key={r.id}>
                  {headers.map((k) => (
                    <td key={k}>
                      {k === "is_active" ? (
                        <span className={"badge " + (r.is_active ? "badge-ok" : "")}>
                          {cell(r, k)}
                        </span>
                      ) : (
                        cell(r, k)
                      )}
                    </td>
                  ))}
                  <td>{!busy && <ActionMenu name={String(r[name])} items={actions(r)} />}</td>
                </tr>
              ))}
            </MasterTable>
          ) : (
            <p>No matching records.</p>
          )}
          <MasterPagination
            count={rows.length}
            page={current}
            size={size}
            go={go}
            resize={(n) => {
              resize(n);
              go(1);
            }}
          />
        </>
      )}
    </MasterLayout>
  );
}
