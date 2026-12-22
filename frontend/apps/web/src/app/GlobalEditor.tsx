import { DateControl } from "@platform/ui";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { errorMessage } from "@platform/api-client";
import { label, rows, scopes, type Data, type Entry, type Save } from "./globalData";

function local(value: unknown) {
  if (!value) return "";
  const date = new Date(String(value));
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}
export function Editor({
  page,
  row,
  data,
  save,
  busy,
  close,
  user,
  assignment,
}: {
  page: string;
  row: Entry;
  data: Data;
  save: Save;
  busy: boolean;
  close: () => void;
  user: string;
  assignment: string;
}) {
  const [module, setModule] = useState(String(row.module || ""));
  const [scope, setScope] = useState(String(row.scope_type || "self"));
  const [role, setRole] = useState(String(row.role || ""));
  const mapping = page === "user-roles",
    editing = !!row.id,
    isMenu = page.includes("menus");
  const needsScope = !!scopes[scope];
  const targets = useQuery({
    queryKey: ["global", assignment, scope],
    enabled: mapping && needsScope && !editing,
    queryFn: ({ signal }) => rows(scope, signal),
  });
  const employee = data.roles?.find((r) => r.id === role)?.code === "EMPLOYEE";
  const protectedGlobal =
    row.module_code === "GLOBAL" ||
    (data.modules?.some((r) => r.id === module && r.module_code === "GLOBAL") && editing);
  function field(key: string, title: string, required = true, locked = false, type = "text") {
    return (
      <label className="field">
        <span className="control-caption">{title}</span>
        <DateControl
          type={type}
          name={key}
          required={required}
          disabled={locked}
          defaultValue={
            type === "datetime-local"
              ? local(row[key])
              : String(row[key] ?? (type === "number" ? 0 : ""))
          }
        />
      </label>
    );
  }
  function pick(key: string, title: string, items: Entry[], change?: (id: string) => void) {
    return (
      <label className="field">
        <span className="control-caption">{title}</span>
        <select
          name={key}
          required
          disabled={editing || (key === "user" && !!row.user)}
          defaultValue={String(row[key] || "")}
          onChange={(e) => change?.(e.target.value)}
        >
          <option value="">Select {title.toLowerCase()}</option>
          {items.map((r) => (
            <option key={r.id} value={r.id}>
              {label(r)}
            </option>
          ))}
        </select>
      </label>
    );
  }
  return (
    <form
      className="panel-body"
      onSubmit={(e) => {
        e.preventDefault();
        const form = new FormData(e.currentTarget);
        const json: Partial<Entry> = {};
        form.forEach((v, k) => {
          if (k === "expires_at" || k === "valid_from") {
            if (!v) {
              if (k === "expires_at") json[k] = null;
            } else if (v !== local(row[k])) json[k] = new Date(String(v)).toISOString();
          } else json[k] = k === "order" ? Number(v) : String(v).trim();
        });
        if (mapping && !editing && row.user) json.user = row.user;
        if (mapping) json.is_default = form.has("is_default");
        if (!protectedGlobal) json.is_active = form.has("is_active");
        save(json, row.id);
      }}
    >
      <fieldset disabled={busy} className="grid-form">
        {mapping ? (
          <>
            {pick(
              "user",
              "User",
              data.users.filter((r) => r.id === row.user || (r.id !== user && r.is_active)),
            )}
            {pick(
              "role",
              "Role",
              data.roles.filter(
                (r) => r.id === row.role || (r.code !== "SUPER_ADMIN" && r.is_active),
              ),
              (id) => {
                setRole(id);
                setScope("self");
              },
            )}
            <label className="field">
              Scope
              <select
                name="scope_type"
                value={scope}
                disabled={editing}
                onChange={(e) => setScope(e.target.value)}
              >
                {(employee
                  ? ["self"]
                  : ["self", "team", "department", "company", "branch", "project", "tenant"]
                ).map((k) => (
                  <option key={k} value={k}>
                    {k}
                  </option>
                ))}
              </select>
            </label>
            {needsScope &&
              (editing ? (
                <p>
                  Scope
                  <br />
                  {[row.scope_code, row.scope_label].filter(Boolean).join(" · ") || row.scope_type}
                </p>
              ) : targets.error ? (
                <p role="alert">{errorMessage(targets.error)}</p>
              ) : (
                <div key={scope}>
                  {pick(
                    "scope_id",
                    scope,
                    (targets.data?.items || [])
                      .filter((item) => item.is_active !== false)
                      .map((item) =>
                        scope === "branch"
                          ? { ...item, name: item.branch_name, code: item.branch_code }
                          : item,
                      ),
                  )}
                </div>
              ))}
            {field("valid_from", "Valid from (local)", false, false, "datetime-local")}
            {field("expires_at", "Expires (local)", false, false, "datetime-local")}
            <label>
              <input type="checkbox" name="is_default" defaultChecked={!!row.is_default} /> Default
              at login
            </label>
          </>
        ) : (
          <>
            {isMenu && pick("module", "Module", data.modules, setModule)}
            {page === "sub-menus" && (
              <div key={module}>
                {pick(
                  "parent",
                  "Parent menu",
                  data.menus.filter((r) => r.module === module),
                )}
              </div>
            )}
            {field("name", "Name")}
            {field(
              isMenu ? "menu_code" : page === "modules" ? "module_code" : "code",
              "Code",
              true,
              editing && !!(row.code || row.menu_code || row.module_code),
            )}
            {page === "roles" ? (
              field("description", "Description", false)
            ) : (
              <>
                {field("icon", "Icon", false)}
                {field("order", "Order", true, false, "number")}
                {isMenu && field("url_name", "URL name", false)}
              </>
            )}
          </>
        )}
        <label>
          <input
            name="is_active"
            type="checkbox"
            disabled={protectedGlobal}
            defaultChecked={row.is_active !== false}
          />{" "}
          Active
        </label>
      </fieldset>
      <footer>
        <button type="button" disabled={busy} onClick={close}>
          Cancel
        </button>
        <button
          className="btn-primary"
          disabled={busy || (!editing && needsScope && !targets.data)}
        >
          Save changes
        </button>
      </footer>
    </form>
  );
}
