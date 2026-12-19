import { useState } from "react";
import { actions, label, type Entry, type Data, type Save } from "./globalData";

function Rule({
  name,
  rule,
  parent,
  enabled,
  busy,
  save,
  role,
  module,
  menu,
}: {
  name: string;
  rule?: Entry;
  parent?: Entry;
  enabled: boolean;
  busy: boolean;
  save: Save;
  role: string;
  module: string;
  menu: string | null;
}) {
  const active = rule?.is_active ? rule : undefined;
  const source = active || parent;
  const initial = actions.filter((a) => source?.can_view && source["can_" + a]);
  const [values, set] = useState(initial);
  const dirty = actions.some((a) => initial.includes(a) !== values.includes(a));
  return (
    <tr>
      <td>
        <strong>{name}</strong>
        <div className="muted">{active ? "Explicit" : parent ? "Inherited" : "No grant"}</div>
      </td>
      {actions.map((action) => (
        <td key={action}>
          <input
            type="checkbox"
            aria-label={name + " " + action}
            checked={values.includes(action)}
            disabled={!enabled || busy || (action !== "view" && !values.includes("view"))}
            onChange={(e) =>
              set(
                e.target.checked
                  ? [...values, action]
                  : action === "view"
                    ? []
                    : values.filter((v) => v !== action),
              )
            }
          />
        </td>
      ))}
      <td>
        {enabled && (
          <div className="row">
            <button
              className="btn-primary"
              disabled={busy || !dirty}
              onClick={() => {
                const json: Partial<Entry> = { role, module, menu, is_active: true };
                for (const a of actions) json["can_" + a] = values.includes(a);
                save(json, rule?.id);
              }}
            >
              Save
            </button>
            {active && (
              <button
                disabled={busy}
                onClick={() => {
                  if (
                    window.confirm(
                      "Clear this rule for " +
                        name +
                        "? " +
                        (menu
                          ? "Parent permissions will apply."
                          : "This module will have no default grant."),
                    )
                  )
                    save({ is_active: false }, active.id);
                }}
              >
                {menu ? "Inherit" : "Clear"}
              </button>
            )}
          </div>
        )}
      </td>
    </tr>
  );
}

export function Matrix({
  data,
  page,
  save,
  busy,
  rights,
}: {
  data: Data;
  page: string;
  save: Save;
  busy: boolean;
  rights: string[];
}) {
  const [role, setRole] = useState(
    data.roles.find((r) => r.code === "EMPLOYEE")?.id || data.roles[0]?.id || "",
  );
  const [module, setModule] = useState(data.modules[0]?.id || "");
  const [search, setSearch] = useState("");
  const locked = data.roles.find((r) => r.id === role)?.code === "SUPER_ADMIN";
  const rules = data["role-permissions"].filter((r) => r.role === role && r.module === module);
  function rule(id: string | null) {
    return rules.find((r) => r.menu === id);
  }
  const root = rule(null);
  const menus = data.menus.filter((r) => r.module === module);
  const list = [
    { id: null, name: String(data.modules.find((m) => m.id === module)?.name), parent: undefined },
    ...menus.flatMap((m) => {
      const parent = root?.is_active ? root : undefined;
      const direct = rule(m.id);
      return [
        { id: m.id, name: String(m.name), parent },
        ...data["sub-menus"]
          .filter((r) => r.parent === m.id)
          .map((r) => ({
            id: r.id,
            name: m.name + " / " + r.name,
            parent: direct?.is_active ? direct : parent,
          })),
      ];
    }),
  ].filter(
    (r) =>
      (page === "action-permission" || (page === "menu-permission" ? r.id : !r.id)) &&
      r.name.toLowerCase().includes(search.toLowerCase()),
  );
  return (
    <>
      <div className="gbar">
        <label>
          Role
          <select disabled={busy} value={role} onChange={(e) => setRole(e.target.value)}>
            {data.roles.map((r) => (
              <option key={r.id} value={r.id}>
                {label(r)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Module
          <select disabled={busy} value={module} onChange={(e) => setModule(e.target.value)}>
            {data.modules.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Filter
          <input
            type="search"
            value={search}
            placeholder="Find a resource"
            onChange={(e) => setSearch(e.target.value)}
          />
        </label>
      </div>
      <p className="muted">
        {locked
          ? "Super Admin rules are protected."
          : "Save each row separately. An explicit rule replaces all parent actions. Turn View off and save to deny access."}
      </p>
      {!role || !module || !list.length ? (
        <p>No matching resources.</p>
      ) : (
        <div className="gscroll">
          <table>
            <thead>
              <tr>
                {["Resource", ...actions, "Rule"].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {list.map((r) => {
                const direct = rule(r.id);
                return (
                  <Rule
                    key={JSON.stringify([role, module, r.id, direct, r.parent])}
                    name={r.name}
                    role={role}
                    module={module}
                    menu={r.id}
                    rule={direct}
                    parent={r.parent}
                    enabled={!locked && rights.includes(direct ? "edit" : "add")}
                    busy={busy}
                    save={save}
                  />
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
