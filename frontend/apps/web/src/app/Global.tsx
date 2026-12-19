import { Users } from "./Users";
import { useSearchParams } from "react-router-dom";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { apiFetch, errorMessage } from "@platform/api-client";
import { useAuth } from "@platform/auth";
import type { Navigation } from "../components/RoleSwitcher";
import { Editor } from "./GlobalEditor";
import { Matrix } from "./GlobalMatrix";
import {
  pages,
  base,
  rows,
  label,
  date,
  columns,
  type Page,
  type Entry,
  type Data,
  type Save,
} from "./globalData";
import styles from "../styles/global.css?inline";

const keys: Record<string, string> = {
  sessions: "users",
  audit: "roles",
  modules: "module-master",
  menus: "menu-master",
  "sub-menus": "sub-menu-master",
  "user-roles": "user-role-mapping",
};
export default function Global() {
  const { me } = useAuth();
  const { screen } = useParams();
  const [params] = useSearchParams();
  const assignment = me?.active_assignment_id;
  const nav = useQuery({
    queryKey: ["navigation", assignment],
    enabled: !!assignment,
    queryFn: ({ signal }) => apiFetch<Navigation>(base + "navigation/", { signal }),
  });
  if (nav.isLoading) return <p>Loading navigation...</p>;
  if (
    !me?.permissions.manage_access ||
    !assignment ||
    !screen ||
    !Object.prototype.hasOwnProperty.call(pages, screen)
  )
    return <p>Administrator access required.</p>;
  const module = nav.data?.modules.find(
    (m) => m.code === "GLOBAL" || (!m.code && m.name === "Global"),
  );
  function allowed(key: string) {
    return (
      module?.menus.flatMap((m) =>
        m.subMenus.flatMap((name, i) =>
          (m.subMenuCodes?.[i] || name.toLowerCase().split(" ").join("-")) === key
            ? nav.data?.actions[m.subMenuIds[i]] || []
            : [],
        ),
      ) || []
    );
  }
  const rights = allowed(keys[screen] || screen);
  const matrix = screen.endsWith("-permission");
  const permitted = matrix
    ? rights.filter((r) => allowed("action-permission").includes(r))
    : rights;
  if (!permitted.includes("view")) return <p>This screen is unavailable for the current role.</p>;
  if (screen === "users")
    return (
      <Users
        assignment={assignment}
        rights={rights}
        mapping={allowed("user-role-mapping")}
        audit={allowed("roles").includes("view")}
      />
    );
  return (
    <Workspace
      key={screen + assignment + params.toString()}
      page={screen as Page}
      assignment={assignment}
      user={me.user.id}
      rights={permitted}
      matrix={matrix}
    />
  );
}

function Workspace({
  page,
  assignment,
  user,
  rights,
  matrix,
}: {
  page: Page;
  assignment: string;
  user: string;
  rights: string[];
  matrix: boolean;
}) {
  const cache = useQueryClient();
  const [params] = useSearchParams();
  const target = ["user-roles", "sessions", "audit"].includes(page)
    ? params.get("user") || undefined
    : undefined;
  const [editing, edit] = useState<Entry>();
  const [search, find] = useState("");
  const [status, filter] = useState("");
  const [index, go] = useState(1);
  const resource = matrix ? "role-permissions" : page;
  const audit = page === "audit";
  const hierarchy = page === "role-hierarchy";
  const sessions = page === "sessions";
  const writable = ["roles", "modules", "menus", "sub-menus", "user-roles"].includes(page);
  const query = useQuery({
    queryKey: ["global", assignment, page, target, audit ? index : 0],
    refetchInterval: sessions ? 30000 : false,
    queryFn: async ({ signal }) => {
      const sources = matrix
        ? ["roles", "modules", "menus", "sub-menus", "role-permissions"]
        : hierarchy
          ? ["roles", "user-roles"]
          : page === "user-roles"
            ? ["users", "roles", page]
            : page === "sub-menus"
              ? ["modules", "menus", page]
              : page === "menus"
                ? ["modules", page]
                : [page];
      const data: Data = {};
      let count = 0;
      await Promise.all(
        sources.map(async (key) => {
          const result = await rows(
            key,
            signal,
            audit ? index : undefined,
            audit || sessions ? target : undefined,
          );
          data[key] = result.items.sort((a, b) => Number(a.order || 0) - Number(b.order || 0));
          if (key === page) count = result.count;
        }),
      );
      if (hierarchy) {
        data[page] = data.roles.flatMap((role) => {
          const grants = data["user-roles"].filter(
            (r) => r.role === role.id && r.is_active && !r.revoked_at,
          );
          return [...new Set(grants.map((g) => String(g.scope_type)))].map((scope) => {
            const list = grants.filter((g) => g.scope_type === scope);
            return {
              id: role.id + scope,
              role: role.id,
              scope,
              assignments: list.length,
              defaults: list.filter((g) => g.is_default).length,
            };
          });
        });
      }
      return { data, count };
    },
  });
  const mutation = useMutation({
    mutationFn: ({ json, id }: { json: Partial<Entry>; id?: string }) =>
      apiFetch(base + resource + "/" + (id ? id + "/" : "") + (sessions ? "revoke/" : ""), {
        method: sessions || !id ? "POST" : "PATCH",
        json,
      }),
    onSuccess: async () => {
      edit(undefined);
      await Promise.all(
        ["global", "navigation", "my-roles"].map((key) =>
          cache.invalidateQueries({ queryKey: [key] }),
        ),
      );
    },
  });
  const save: Save = (json, id) => mutation.mutate({ json, id });
  function open(row?: Entry) {
    mutation.reset();
    edit(row);
  }
  const data = query.data?.data || {};
  const lookup = (key: string, id: unknown) => data[key]?.find((r) => r.id === id);
  const headers = columns[page] || [];
  function cell(row: Entry, key: string): string {
    const value = row[key];
    switch (key) {
      case "scope":
        return (
          [row.scope_code, row.scope_label].filter(Boolean).join(" · ") ||
          String(row.scope || row.scope_type)
        );
      case "status":
        return row.revoked_at
          ? "Revoked"
          : !row.is_active
            ? "Inactive"
            : row.expires_at && Date.parse(String(row.expires_at)) <= Date.now()
              ? "Expired"
              : row.valid_from && Date.parse(String(row.valid_from)) > Date.now()
                ? "Scheduled"
                : "Active";
      case "type":
        return row.is_system ? "System" : "Custom";
      case "session":
        return row.signed_in ? "Signed in" : "Signed out";
      case "full_name":
        return [row.first_name, row.last_name].join(" ").trim() || "-";
      case "default":
        return row.is_default ? "Yes" : "No";
      case "user":
        return label(lookup("users", value));
      case "role":
        return label(lookup("roles", value));
      case "parent":
        return label(lookup("menus", value));
      case "module":
        return label(lookup("modules", value));
      case "valid_from":
      case "created_at":
      case "login_at":
      case "expires_at":
      case "last_switched_at":
        return date(value);
      default:
        return String(value ?? "") || "-";
    }
  }
  const all = (data[page] || []).filter(
    (r) => page !== "user-roles" || !target || r.user === target,
  );
  const filtered = all.filter(
    (r) =>
      (!status || cell(r, "status") === status) &&
      headers.some((k) => cell(r, k).toLowerCase().includes(search.toLowerCase().trim())),
  );
  const count = audit ? query.data?.count || 0 : filtered.length;
  const total = Math.max(1, Math.ceil(count / 12));
  const current = Math.min(index, total);
  const visible = audit ? filtered : filtered.slice((current - 1) * 12, current * 12);
  const busy = mutation.isPending;
  const canEdit = (r: Entry) =>
    writable &&
    rights.includes("edit") &&
    !r.is_system &&
    !r.revoked_at &&
    r.user !== user &&
    lookup("roles", r.role)?.code !== "SUPER_ADMIN";
  return (
    <section className="global panel">
      <style>{styles}</style>
      <div className="panel-head">
        <h1>
          {editing ? (editing.id ? "Edit · " : "Add · ") : ""}
          {pages[page]}
          {target
            ? " · " + (lookup("users", target)?.username || params.get("name") || "Selected user")
            : ""}
        </h1>
        <div className="row">
          {editing ? (
            <button disabled={busy} onClick={() => open()}>
              Back
            </button>
          ) : (
            <>
              {page === "users" && (
                <Link className="btn" to="/global/sessions">
                  Sessions
                </Link>
              )}
              {page === "roles" && (
                <Link className="btn" to="/global/audit">
                  Audit history
                </Link>
              )}
              <Link
                className="btn"
                to={
                  target
                    ? "/global/users"
                    : audit
                      ? "/global/roles"
                      : sessions
                        ? "/global/users"
                        : "/"
                }
              >
                Back
              </Link>
              {writable && rights.includes("add") && (
                <button
                  className="btn-primary"
                  onClick={() => open(target ? { id: "", user: target } : { id: "" })}
                >
                  + Add
                </button>
              )}
            </>
          )}
        </div>
      </div>
      {mutation.error && <p role="alert">{errorMessage(mutation.error)}</p>}
      {mutation.isSuccess && (
        <p role="status">{sessions ? "Session revoked." : "Changes saved."}</p>
      )}
      {query.isPending ? (
        <p>Loading records...</p>
      ) : query.error ? (
        <p role="alert">
          {errorMessage(query.error)} <button onClick={() => query.refetch()}>Retry</button>
        </p>
      ) : editing ? (
        <Editor
          {...{ page, data, user, assignment, busy, save }}
          row={editing}
          close={() => open()}
        />
      ) : matrix ? (
        <Matrix {...{ page, data, busy, save, rights }} />
      ) : (
        <>
          {hierarchy && (
            <p>
              Roles are independent. This summary groups enabled assignments by scope. Roles do not
              inherit from each other.
            </p>
          )}
          {!audit && (
            <div className="gbar">
              <label>
                Search
                <input
                  type="search"
                  value={search}
                  placeholder={"Search " + pages[page].toLowerCase()}
                  onChange={(e) => {
                    find(e.target.value);
                    go(1);
                  }}
                />
              </label>
              {headers.includes("status") && (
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
                    {[...new Set(all.map((r) => cell(r, "status")))].map((k) => (
                      <option key={k}>{k}</option>
                    ))}
                  </select>
                </label>
              )}
              <button onClick={() => query.refetch()}>Refresh</button>
            </div>
          )}
          {!visible.length ? (
            <p>No matching records.</p>
          ) : (
            <div className="gscroll">
              <table>
                <thead>
                  <tr>
                    {headers.map((k) => (
                      <th key={k}>{k.split("_").join(" ")}</th>
                    ))}
                    {(writable || sessions) && <th>Action</th>}
                  </tr>
                </thead>
                <tbody>
                  {visible.map((r) => (
                    <tr key={r.id}>
                      {headers.map((k) => {
                        const text = cell(r, k);
                        return (
                          <td key={k}>
                            {k === "status" || k === "session" ? (
                              <span
                                className={
                                  "badge " +
                                  (["Active", "Signed in"].includes(text) ? "badge-ok" : "")
                                }
                              >
                                {text}
                              </span>
                            ) : (
                              text
                            )}
                          </td>
                        );
                      })}
                      {writable && (
                        <td>
                          {canEdit(r) ? <button onClick={() => open(r)}>Edit</button> : "Read only"}
                        </td>
                      )}
                      {sessions && (
                        <td>
                          {r.current ? (
                            "Current"
                          ) : rights.includes("edit") ? (
                            <button
                              disabled={busy}
                              onClick={() => {
                                if (
                                  window.confirm("Sign out " + r.username + " from this session?")
                                )
                                  save({}, r.id);
                              }}
                            >
                              Revoke
                            </button>
                          ) : (
                            "Read only"
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <footer>
            <span>{count} records</span>
            <button disabled={current <= 1} onClick={() => go(current - 1)}>
              Previous
            </button>
            {current} / {total}
            <button disabled={current >= total} onClick={() => go(current + 1)}>
              Next
            </button>
          </footer>
        </>
      )}
    </section>
  );
}
