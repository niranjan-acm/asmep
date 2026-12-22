import { EmployeeProgress } from "./EmployeeProgress";
import { ResetLogin } from "./SuperAdmin";
import { roleLabels } from "@platform/auth";
import { Assignment } from "./Access";
import { patch, post } from "@platform/api-client";
import {
  Button,
  Field,
  Input,
  Loading,
  Notice,
  PageHeader,
  Panel,
  Select,
  StatusBadge,
} from "@platform/ui";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { HR, useAction, useDetail, useList } from "../api";
import { ErrorNote, RequireHr, useAccess } from "../components/common";
import { fmtDate } from "../format";
import type { Company, Employee, Named } from "../types";

export function EmployeeForm() {
  const { directory } = useAccess();
  const [created, setCreated] = useState(false);
  const nav = useNavigate();
  const companies = useList<Company & { is_active: boolean }>("companies");
  const branches = useList<{
    id: string;
    company: string;
    branch_name: string;
    is_active: boolean;
  }>("branches", { is_active: true });
  const depts = useList<Named & { company: string }>("departments", { is_active: true });
  const desigs = useList<Named & { company?: string }>("designations", { is_active: true });
  const shifts = useList<Named>("shifts", { is_active: true });
  const managers = useList<Employee>("employees");
  const [f, setF] = useState<Record<string, string>>({
    employment_type: "full_time",
    status: "active",
    date_of_joining: new Date().toLocaleDateString("en-CA"),
  });
  const set = (k: string) => (e: { target: { value: string } }) =>
    setF((s) => ({ ...s, [k]: e.target.value }));
  const create = useAction(
    (v: object) => post<Employee>(`${HR}/employees/`, v),
    ["employees", "leave-balances"],
  );

  function submit(e: FormEvent) {
    e.preventDefault();
    const body = Object.fromEntries(Object.entries(f).filter(([, v]) => v !== ""));
    create.mutate(body, {
      onSuccess: (emp) => (directory ? nav(`/hrms/employees/${emp.id}`) : setCreated(true)),
    });
  }
  const opts = (rows?: Named[]) =>
    rows?.map((r) => (
      <option key={r.id} value={r.id}>
        {r.name}
      </option>
    ));

  return (
    <RequireHr right="employee.create">
      {created && <Notice tone="ok">Employee created.</Notice>}
      <div className="emp-create">
        <EmployeeProgress state="draft" />
        <Panel title="Add employee">
          <form className="stack" onSubmit={submit}>
            <ErrorNote error={create.error} />
            <div className="grid-form">
              <Field label="Employee code">
                <Input value={f.employee_code ?? ""} onChange={set("employee_code")} required />
              </Field>
              <Field label="First name">
                <Input value={f.first_name ?? ""} onChange={set("first_name")} required />
              </Field>
              <Field label="Last name">
                <Input value={f.last_name ?? ""} onChange={set("last_name")} />
              </Field>
              <Field label="Work email">
                <Input type="email" value={f.work_email ?? ""} onChange={set("work_email")} />
              </Field>
              <Field label="Phone">
                <Input value={f.phone ?? ""} onChange={set("phone")} />
              </Field>
              <Field label="Joining date">
                <Input
                  type="date"
                  value={f.date_of_joining}
                  onChange={set("date_of_joining")}
                  required
                />
              </Field>
              <Field label="Company">
                <Select
                  value={f.company ?? ""}
                  onChange={(e) =>
                    setF({
                      ...f,
                      company: e.target.value,
                      branch: "",
                      department: "",
                      designation: "",
                    })
                  }
                  required
                >
                  <option value="">Select…</option>
                  {opts(companies.data?.filter((row) => row.is_active))}
                </Select>
              </Field>
              <Field label="Branch">
                <Select value={f.branch ?? ""} onChange={set("branch")}>
                  <option value="">Select branch</option>
                  {branches.data
                    ?.filter((row) => row.is_active && row.company === f.company)
                    .map((row) => (
                      <option key={row.id} value={row.id}>
                        {row.branch_name}
                      </option>
                    ))}
                </Select>
              </Field>
              <Field label="Department">
                <Select value={f.department ?? ""} onChange={set("department")}>
                  <option value="">None</option>
                  {opts(depts.data?.filter((row) => row.company === f.company))}
                </Select>
              </Field>
              <Field label="Designation">
                <Select value={f.designation ?? ""} onChange={set("designation")}>
                  <option value="">None</option>
                  {opts(desigs.data?.filter((row) => !row.company || row.company === f.company))}
                </Select>
              </Field>
              <Field label="Shift">
                <Select value={f.shift ?? ""} onChange={set("shift")}>
                  <option value="">None</option>
                  {opts(shifts.data)}
                </Select>
              </Field>
              <Field label="Reports to">
                <Select value={f.reports_to ?? ""} onChange={set("reports_to")}>
                  <option value="">Nobody</option>
                  {managers.data?.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.full_name} ({m.employee_code})
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Employment type">
                <Select value={f.employment_type} onChange={set("employment_type")}>
                  {["full_time", "part_time", "contract", "intern"].map((t) => (
                    <option key={t} value={t}>
                      {t.replace("_", " ")}
                    </option>
                  ))}
                </Select>
              </Field>
            </div>
            <div className="row emp-form-actions">
              <Button variant="primary" type="submit" disabled={create.isPending}>
                Save draft
              </Button>
              <Link to="/hrms/employees">Cancel</Link>
            </div>
          </form>
        </Panel>
      </div>
    </RequireHr>
  );
}

export function EmployeeDetail() {
  const { id } = useParams();
  const { isHr, admin, me } = useAccess();
  const emp = useDetail<Employee>("employees", id);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("employee");
  const [leaving, setLeaving] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const refresh = ["employees"];
  const login = useAction((v: object) => post(`${HR}/employees/${id}/create-login/`, v), refresh);
  const setRoleM = useAction(
    (r: string) => post(`${HR}/employees/${id}/set-role/`, { role: r }),
    refresh,
  );
  const offboard = useAction((v: object) => post(`${HR}/employees/${id}/offboard/`, v), refresh);
  const edit = useAction((v: object) => patch(`${HR}/employees/${id}/`, v), refresh);

  if (emp.isLoading) return <Loading />;
  if (!emp.data)
    return (
      <Notice tone="bad">Employee not found, or you do not have access to this person.</Notice>
    );
  const e = emp.data;
  const left = e.status === "resigned" || e.status === "terminated";

  return (
    <div className="stack">
      <PageHeader
        title={e.full_name}
        subtitle={`${e.employee_code} · ${e.designation_name ?? "No designation"}`}
        actions={
          <Link to="/hrms/employees">
            <Button>Back to employees</Button>
          </Link>
        }
      />
      {msg && <Notice tone="ok">{msg}</Notice>}
      <div className="grid-2">
        <Panel title="Details">
          <dl className="kv">
            <dt>Status</dt>
            <dd>
              <StatusBadge status={e.status} />
            </dd>
            <dt>Department</dt>
            <dd>{e.department_name ?? "-"}</dd>
            <dt>Reports to</dt>
            <dd>{e.manager_name ?? "-"}</dd>
            <dt>Work email</dt>
            <dd>{e.work_email || "-"}</dd>
            <dt>Phone</dt>
            <dd>{e.phone || "-"}</dd>
            <dt>Joined</dt>
            <dd>{fmtDate(e.date_of_joining)}</dd>
            {e.date_of_leaving && (
              <>
                <dt>Left</dt>
                <dd>{fmtDate(e.date_of_leaving)}</dd>
              </>
            )}
            {e.username && (
              <>
                <dt>Username</dt>
                <dd>{e.username}</dd>
              </>
            )}
            <dt>Login role</dt>
            <dd>{e.role ? roleLabels[e.role as keyof typeof roleLabels] : "No login yet"}</dd>
          </dl>
        </Panel>
        {admin && e.profile_status === "active" && !left && e.user !== me?.user.id && (
          <Panel title="Access">
            <div className="stack">
              <ErrorNote error={login.error ?? setRoleM.error} />
              {e.user && <ResetLogin key={e.id} id={e.id} />}
              {e.user ? (
                <div className="row">
                  <Select
                    aria-label="Role"
                    value={e.role ?? "employee"}
                    onChange={(ev) =>
                      setRoleM.mutate(ev.target.value, { onSuccess: () => setMsg("Role updated.") })
                    }
                  >
                    {Object.entries(roleLabels).map(([r, label]) => (
                      <option key={r} value={r}>
                        {label}
                      </option>
                    ))}
                  </Select>
                  <span className="muted">Changing a role applies on their next request.</span>
                </div>
              ) : (
                <form
                  className="stack"
                  onSubmit={(ev) => {
                    ev.preventDefault();
                    login.mutate(
                      { username, password, role },
                      {
                        onSuccess: () => {
                          setPassword("");
                          setMsg("Login created.");
                        },
                      },
                    );
                  }}
                >
                  <div className="grid-form access-credentials">
                    <Field label="Username">
                      <Input
                        value={username}
                        onChange={(ev) => setUsername(ev.target.value)}
                        required
                      />
                    </Field>
                    <Field label="Initial password" hint="At least 8 characters">
                      <Input
                        type="password"
                        value={password}
                        onChange={(ev) => setPassword(ev.target.value)}
                        required
                      />
                    </Field>
                    <Field label="Role">
                      <Select value={role} onChange={(ev) => setRole(ev.target.value)}>
                        {Object.entries(roleLabels).map(([r, label]) => (
                          <option key={r} value={r}>
                            {label}
                          </option>
                        ))}
                      </Select>
                    </Field>
                  </div>
                  <div>
                    <Button variant="primary" type="submit" disabled={login.isPending}>
                      Create login
                    </Button>
                  </div>
                </form>
              )}
            </div>
          </Panel>
        )}
      </div>
      {admin && e.user && !left && e.user !== me?.user.id && <Assignment key={e.id} id={e.id} />}
      {isHr && !left && (
        <Panel title="Edit and offboard">
          <div className="stack">
            <ErrorNote error={offboard.error ?? edit.error} />
            <div className="row offboard-fields">
              <Field label="Status">
                <Select
                  value={e.status}
                  onChange={(ev) =>
                    edit.mutate(
                      { status: ev.target.value },
                      { onSuccess: () => setMsg("Status updated.") },
                    )
                  }
                >
                  {["probation", "active", "on_notice"].map((s) => (
                    <option key={s} value={s}>
                      {s.replace("_", " ")}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Last working day" showRequiredMark>
                <Input type="date" value={leaving} onChange={(ev) => setLeaving(ev.target.value)} />
              </Field>
              <Button
                variant="danger"
                disabled={!leaving || offboard.isPending}
                onClick={() =>
                  confirm(`Offboard ${e.full_name}? Their login will be disabled.`) &&
                  offboard.mutate(
                    { date_of_leaving: leaving, status: "resigned" },
                    { onSuccess: () => setMsg("Employee offboarded.") },
                  )
                }
              >
                Offboard
              </Button>
            </div>
          </div>
        </Panel>
      )}
    </div>
  );
}
