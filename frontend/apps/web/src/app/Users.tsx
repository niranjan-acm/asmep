import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch, errorMessage } from "@platform/api-client";
import { ActionMenu } from "../components/ActionMenu";
import { base, rows, type Entry } from "./globalData";
import styles from "../styles/global.css?inline";

function SessionBadge({ online, count }: { online: boolean; count?: number }) {
  return (
    <span className={"badge session-state " + (online ? "signed-in" : "signed-out")}>
      <i aria-hidden="true" />
      {online ? "Signed in" : "Signed out"}
      {count !== undefined && <strong>{count}</strong>}
    </span>
  );
}
type Account = {
  id: string;
  username: string;
  first_name: string;
  last_name: string;
  roles: string[];
  email: string;
  employee_code?: string;
  is_active: boolean;
  signed_in: boolean;
  protected: boolean;
};
type Mode = "Add User" | "View Details" | "Edit User" | "Reset Password";
export function Users({
  assignment,
  rights,
  mapping,
  audit,
}: {
  assignment: string;
  rights: string[];
  mapping: string[];
  audit: boolean;
}) {
  const navigate = useNavigate(),
    client = useQueryClient();
  const [form, setForm] = useState<{ mode: Mode; user?: Account }>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [search, find] = useState(""),
    [status, filter] = useState(""),
    [role, select] = useState("");
  const [session, setSession] = useState("");
  const [page, go] = useState(1);
  const list = useQuery({
    queryKey: ["global", assignment, "directory"],
    refetchInterval: form ? false : 30000,
    queryFn: async ({ signal }) => (await rows("users", signal)).items as unknown as Account[],
  });
  const users = list.data || [];
  const matching = users.filter(
    (u) =>
      (!role || u.roles?.includes(role)) &&
      (!status || u.is_active === (status === "Active")) &&
      [u.username, u.first_name, u.last_name, u.email, u.employee_code, ...(u.roles || [])]
        .join(" ")
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
  );
  const signedIn = matching.filter((u) => u.signed_in).length;
  const filtered = session ? matching.filter((u) => u.signed_in === (session === "in")) : matching;
  const total = Math.max(1, Math.ceil(filtered.length / 12)),
    current = Math.min(page, total);
  function open(mode?: Mode, user?: Account) {
    setError("");
    setNotice("");
    setForm(mode ? { mode, user } : undefined);
  }
  async function save(data: Record<string, unknown>, user?: Account) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await apiFetch<Account>(base + "users/" + (user ? user.id + "/" : ""), {
        method: user ? "PATCH" : "POST",
        json: data,
      });
      await client.invalidateQueries({ queryKey: ["global", assignment] });
      open();
      setNotice(
        !user && !result.employee_code
          ? "Account created. Set a default role in Manage Roles before sign-in."
          : "Changes saved.",
      );
      if (!user) {
        find(result.username);
        filter("");
        select("");
        setSession("");
        go(1);
      }
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  function actions(u: Account) {
    const items = [{ label: "View Details", run: () => open("View Details", u) }];
    const edit = rights.includes("edit") && !u.protected;
    if (edit)
      items.push(
        { label: "Edit User", run: () => open("Edit User", u) },
        { label: "Reset Password", run: () => open("Reset Password", u) },
      );
    function link(label: string, target: string) {
      items.push({
        label,
        run: () =>
          navigate(
            "/global/" + target + "?user=" + u.id + "&name=" + encodeURIComponent(u.username),
          ),
      });
    }
    if (mapping.includes("view")) link("Manage Roles", "user-roles");
    if (edit) {
      const label = u.is_active ? "Deactivate User" : "Activate User";
      items.push({
        label,
        run: () => {
          if (
            window.confirm(
              label +
                " · " +
                u.username +
                "?" +
                (u.is_active ? " All active sessions will end." : ""),
            )
          )
            void save({ is_active: !u.is_active }, u);
        },
      });
    }
    link("Active Sessions", "sessions");
    if (audit) link("Audit History", "audit");
    return items;
  }
  return (
    <section className="global panel">
      <style>{styles}</style>
      <div className="panel-head">
        <h1>{form ? form.mode + (form.user ? " · " + form.user.username : "") : "Users"}</h1>
        <div className="row">
          {form ? (
            <button disabled={busy} onClick={() => open()}>
              Back
            </button>
          ) : (
            <>
              <Link className="btn" to="/global/sessions">
                Sessions
              </Link>
              <Link className="btn" to="/">
                Back
              </Link>
              {rights.includes("add") && (
                <button className="btn-primary" onClick={() => open("Add User")}>
                  + Add User
                </button>
              )}
            </>
          )}
        </div>
      </div>
      {(error || list.error) && <p role="alert">{error || errorMessage(list.error)}</p>}
      {notice && <p role="status">{notice}</p>}
      {form ? (
        <AccountForm {...form} {...{ assignment, save, busy }} link={mapping.includes("add")} />
      ) : list.isPending ? (
        <p>Loading users...</p>
      ) : (
        <>
          <div className="gbar user-filters">
            <label>
              Search
              <input
                type="search"
                placeholder="Name, username or email"
                value={search}
                onChange={(e) => {
                  find(e.target.value);
                  go(1);
                }}
              />
            </label>
            <label>
              Role
              <select
                value={role}
                onChange={(e) => {
                  select(e.target.value);
                  go(1);
                }}
              >
                <option value="">All roles</option>
                {[...new Set(users.flatMap((u) => u.roles || []))].sort().map((r) => (
                  <option key={r}>{r}</option>
                ))}
              </select>
            </label>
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
            <label>
              Session
              <select
                value={session}
                onChange={(e) => {
                  setSession(e.target.value);
                  go(1);
                }}
              >
                <option value="">All sessions</option>
                <option value="in">Signed in</option>
                <option value="out">Signed out</option>
              </select>
            </label>
            <button onClick={() => list.refetch()}>Refresh</button>
          </div>
          {list.data && (
            <div
              className="session-counts"
              role="group"
              aria-label="Session counts before session filter"
            >
              <SessionBadge online count={signedIn} />
              <SessionBadge online={false} count={matching.length - signedIn} />
              <span className="muted">
                {matching.length} users ·{" "}
                {list.isError
                  ? "Refresh failed"
                  : list.isFetching
                    ? "Refreshing..."
                    : "Refreshes every 30s"}
              </span>
            </div>
          )}
          <div className="gscroll">
            <table>
              <thead>
                <tr>
                  {["Name", "Username", "Email", "Roles", "Status", "Session", "Action"].map(
                    (h) => (
                      <th key={h}>{h}</th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {filtered.slice((current - 1) * 12, current * 12).map((u) => (
                  <tr key={u.id}>
                    <td>
                      {[u.first_name, u.last_name].join(" ").trim() || u.username}
                      <div className="muted">{u.employee_code}</div>
                    </td>
                    <td>{u.username}</td>
                    <td>{u.email || "-"}</td>
                    <td>{u.roles?.join(", ") || "Unassigned"}</td>
                    <td>
                      <span className={"badge " + (u.is_active ? "badge-ok" : "")}>
                        {u.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td>
                      <SessionBadge online={!!u.signed_in} />
                    </td>
                    <td>{!busy && <ActionMenu name={u.username} items={actions(u)} />}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!filtered.length && <p>No matching users.</p>}
          <footer>
            <span>{filtered.length} users</span>
            <button disabled={current === 1} onClick={() => go(current - 1)}>
              Previous
            </button>
            {current} / {total}
            <button disabled={current === total} onClick={() => go(current + 1)}>
              Next
            </button>
          </footer>
        </>
      )}
    </section>
  );
}

function AccountForm({
  user,
  mode,
  link,
  assignment,
  save,
  busy,
}: {
  user?: Account;
  mode: Mode;
  link: boolean;
  assignment: string;
  busy: boolean;
  save: (data: Record<string, unknown>, user?: Account) => Promise<void>;
}) {
  const reset = mode === "Reset Password",
    view = mode === "View Details",
    choose = link && !user?.employee_code && !reset && !view;
  const [error, setError] = useState("");
  const employees = useQuery({
    queryKey: ["global", assignment, "employee-options"],
    enabled: choose,
    queryFn: ({ signal }) => rows("users/employee-options", signal),
  });
  const fields = ["username", "first_name", "last_name", "email"] as const;
  if (view && user)
    return (
      <div className="panel-body grid-form">
        {Object.entries({
          Name: user.first_name + " " + user.last_name,
          Username: user.username,
          Email: user.email,
          Employee: user.employee_code,
          Roles: user.roles?.join(", "),
          Status: user.is_active ? "Active" : "Inactive",
          Session: <SessionBadge online={!!user.signed_in} />,
        }).map(([k, v]) => (
          <div key={k}>
            <p className="muted">{k}</p>
            {v || "-"}
          </div>
        ))}
      </div>
    );
  return (
    <form
      className="panel-body"
      onSubmit={(e) => {
        e.preventDefault();
        setError("");
        const data: Record<string, unknown> = Object.fromEntries(new FormData(e.currentTarget));
        if (data.password !== data.repeat) {
          setError("Passwords do not match.");
          return;
        }
        const { repeat, employee_id, ...payload } = data;
        if (
          employee_id &&
          !window.confirm(
            "Link this employee and grant self-service access? This link cannot be replaced here.",
          )
        )
          return;
        if (
          reset &&
          !window.confirm("Reset password for " + user?.username + " and end all sessions?")
        )
          return;
        void save(employee_id ? { ...payload, employee_id } : payload, user);
      }}
    >
      {error && <p role="alert">{error}</p>}
      {employees.error && <p role="alert">{errorMessage(employees.error)}</p>}
      <fieldset className="grid-form" disabled={busy}>
        {choose && (
          <label className="field">
            Employee (optional)
            <select
              name="employee_id"
              onChange={(e) => {
                const item = employees.data?.items.find((r) => r.id === e.target.value);
                if (!user)
                  for (const name of ["first_name", "last_name", "email"]) {
                    const input = e.target.form?.elements.namedItem(name) as HTMLInputElement;
                    input.value = String(item?.[name === "email" ? "work_email" : name] || "");
                  }
              }}
            >
              <option value="">No employee link</option>
              {employees.data?.items.map((r: Entry) => (
                <option key={r.id} value={r.id}>
                  {r.employee_code} · {r.first_name} {r.last_name}
                </option>
              ))}
            </select>
          </label>
        )}
        {!reset &&
          fields.map((key, i) => (
            <label className="field" key={key}>
              <span className="control-caption">{["Username", "First name", "Last name", "Email"][i]}</span>
              <input
                name={key}
                type={key === "email" ? "email" : "text"}
                defaultValue={user?.[key]}
                maxLength={key === "email" ? 254 : 150}
                required={i === 0}
              />
            </label>
          ))}
        {(!user || reset) &&
          ["password", "repeat"].map((name, i) => (
            <label className="field" key={name}>
              <span className="control-caption">{i ? "Confirm password" : "New password"}</span>
              <input
                type="password"
                autoComplete="new-password"
                required
                maxLength={256}
                name={name}
              />
            </label>
          ))}
      </fieldset>
      <footer>
        <button className="btn-primary" disabled={busy}>
          {reset ? "Reset Password" : user ? "Save changes" : "Create User"}
        </button>
      </footer>
    </form>
  );
}
