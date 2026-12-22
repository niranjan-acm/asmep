import { displayTimestamp } from "@platform/ui";
import { apiFetch, post } from "@platform/api-client";
import {
  Button,
  DataTable,
  Field,
  Input,
  Loading,
  Notice,
  Panel,
  PageHeader,
  Select,
} from "@platform/ui";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { HR, useAction, useList } from "../api";
import { ErrorNote } from "../components/common";
import { scopeSchema } from "../schemas/access";
import type { Named } from "../types";

type Dashboard = {
  active_logins: number;
  missing_logins: number;
  roles: number;
  scoped_grants: number;
  events: {
    id: string;
    actor: string;
    action: string;
    entity: string;
    target: string;
    created_at: string;
  }[];
};
export function SuperAdmin() {
  const q = useQuery({
    queryKey: ["hrms", "dashboard"],
    queryFn: () => apiFetch<Dashboard>(HR + "/access-dashboard/"),
  });
  if (q.error) return <ErrorNote error={q.error} />;
  if (!q.data) return <Loading />;
  const d = q.data;
  return (
    <div className="stack">
      <PageHeader
        title="Super Admin"
        subtitle="Employee accounts and access activity for this tenant."
        actions={
          <Button onClick={() => void q.refetch()} disabled={q.isFetching}>
            Refresh
          </Button>
        }
      />
      <div className="grid-form">
        <Panel title="Employee logins">
          <p>
            <strong>{d.active_logins}</strong> active · {d.missing_logins} without a login
          </p>
          <Link to="../employees">Manage employee access</Link>
        </Panel>
        <Panel title="Permissions">
          <p>
            <strong>{d.roles}</strong> custom roles · {d.scoped_grants} current scoped grants
          </p>
          <Link to="../roles">Manage roles</Link>
        </Panel>
        <Panel title="Master data">
          <p>Companies, departments, locations and shifts</p>
          <Link to="../settings">Open settings</Link>
        </Panel>
      </div>
      <Panel title="Recent security activity">
        <p>Latest 50 events · local time</p>
        <DataTable
          rows={d.events}
          rowKey={(r) => r.id}
          columns={[
            { header: "Time", render: (r) => displayTimestamp(r.created_at) },
            { header: "User", render: (r) => r.actor },
            { header: "Action", render: (r) => r.action.replaceAll("_", " ") },
            {
              header: "Record",
              render: (r) => (
                <>
                  {r.entity.split(".").pop()} ·{" "}
                  {r.entity === "hrms.Employee" ? (
                    <Link to={"../employees/" + r.target}>{r.target}</Link>
                  ) : (
                    r.target
                  )}
                </>
              ),
            },
          ]}
        />
      </Panel>
    </div>
  );
}

type Grant = {
  id: string;
  role_name: string;
  scope: string;
  company_name: string | null;
  department_name: string | null;
  valid_from: string;
  expires_at: string | null;
};
type Role = Named & { permissions: string[] };
export function ScopedAccess({ id, roles }: { id: string; roles: Role[] }) {
  const base = HR + "/employees/" + id + "/";
  const current = useQuery({
    queryKey: ["hrms", "scopes", id],
    queryFn: () => apiFetch<Grant[]>(base + "scopes/"),
  });
  const [scope, setScope] = useState("team");
  const [company, setCompany] = useState("");
  const [error, setError] = useState("");
  const needsCompany = ["company", "department"].includes(scope);
  const companies = useList<Named>("companies", {}, needsCompany);
  const departments = useList<Named>(
    "departments",
    { company },
    scope === "department" && !!company,
  );
  const save = useAction((data: unknown) => post(base + "scopes/", data), ["scopes", "dashboard"]);
  const revoke = useAction(
    (grant_id: string) => post(base + "revoke-scope/", { grant_id }),
    ["scopes", "dashboard"],
  );
  const eligible = roles.filter((role) => role.permissions.length > 0);
  return (
    <Panel title="Scoped roles">
      <div className="stack">
        <p>
          These grants add to existing access. Check the base role and tenant-wide rights before
          assigning a narrower role.
        </p>
        <ErrorNote
          error={
            current.error ?? companies.error ?? departments.error ?? save.error ?? revoke.error
          }
        />
        {current.isLoading ? (
          <Loading />
        ) : (
          <DataTable
            rows={current.data ?? []}
            rowKey={(g) => g.id}
            columns={[
              { header: "Role", render: (g) => g.role_name },
              {
                header: "Scope",
                render: (g) =>
                  [g.scope, g.company_name, g.department_name].filter(Boolean).join(" · "),
              },
              { header: "Starts", render: (g) => displayTimestamp(g.valid_from) },
              {
                header: "Expires",
                render: (g) =>
                  g.expires_at ? displayTimestamp(g.expires_at) : "No expiry",
              },
              {
                header: "Access",
                render: (g) =>
                  g.expires_at && Date.parse(g.expires_at) <= Date.now() ? (
                    "Expired"
                  ) : (
                    <Button
                      small
                      disabled={revoke.isPending}
                      onClick={() => confirm("Revoke this scoped role?") && revoke.mutate(g.id)}
                    >
                      Revoke
                    </Button>
                  ),
              },
            ]}
          />
        )}
        {!eligible.length ? (
          <Notice tone="info">
            Create a role using only employee directory, attendance approval or leave approval
            permissions under Roles &amp; permissions.
          </Notice>
        ) : (
          <form
            className="stack"
            onChange={() => {
              setError("");
              save.reset();
            }}
            onSubmit={(e) => {
              e.preventDefault();
              const form = e.currentTarget;
              const fields = new FormData(form);
              const date = (name: string) => {
                const v = fields.get(name);
                return v ? new Date(String(v)).toISOString() : null;
              };
              const parsed = scopeSchema.safeParse({
                role: fields.get("role"),
                scope,
                company: needsCompany ? company : null,
                department: fields.get("department"),
                valid_from: date("start") ?? undefined,
                expires_at: date("end"),
              });
              if (!parsed.success) {
                setError(parsed.error.issues[0].message);
                return;
              }
              save.mutate(parsed.data, {
                onSuccess: () => {
                  form.reset();
                  setCompany("");
                  setScope("team");
                },
              });
            }}
          >
            <div className="grid-form">
              <Field label="Role">
                <Select name="role" required>
                  <option value="">Choose role</option>
                  {eligible.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Scope">
                <Select
                  value={scope}
                  onChange={(e) => {
                    setScope(e.target.value);
                    setCompany("");
                  }}
                >
                  <option value="team">Reporting team</option>
                  <option value="department">Department</option>
                  <option value="company">Company</option>
                  <option value="self">Self</option>
                </Select>
              </Field>
              {needsCompany && (
                <Field label="Company">
                  <Select value={company} required onChange={(e) => setCompany(e.target.value)}>
                    <option value="">Choose company</option>
                    {companies.data?.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </Select>
                </Field>
              )}
              {scope === "department" && (
                <Field label="Department">
                  <Select key={company} name="department" required>
                    <option value="">Choose department</option>
                    {departments.data?.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </Select>
                </Field>
              )}
              <Field label="Start (local time)" hint="Blank starts immediately">
                <Input name="start" type="datetime-local" />
              </Field>
              <Field label="Expiry (local time)" hint="Blank has no expiry">
                <Input name="end" type="datetime-local" />
              </Field>
            </div>
            {error && <Notice tone="bad">{error}</Notice>}
            {save.isSuccess && <Notice tone="ok">Scoped role assigned.</Notice>}
            <div>
              <Button variant="primary" type="submit" disabled={save.isPending}>
                Assign scoped role
              </Button>
            </div>
          </form>
        )}
      </div>
    </Panel>
  );
}

export function ResetLogin({ id }: { id: string }) {
  const reset = useAction(
    () => post<{ token: string }>(HR + "/employees/" + id + "/reset-login/"),
    ["dashboard"],
  );
  return (
    <div className="stack">
      <div>
        <Button
          type="button"
          disabled={reset.isPending}
          onClick={() =>
            confirm("Invalidate this login password and issue a one-time reset code?") &&
            reset.mutate(undefined)
          }
        >
          Reset password
        </Button>
      </div>
      <ErrorNote error={reset.error} />
      {reset.data && (
        <Notice tone="info">
          Give this code privately to the verified employee. They have 15 minutes to use Forgot
          password on the sign-in page. <strong>{reset.data.token}</strong>{" "}
          <Button small onClick={() => reset.reset()}>
            Hide code
          </Button>
        </Notice>
      )}
    </div>
  );
}
