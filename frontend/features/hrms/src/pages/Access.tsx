import {ScopedAccess} from "./SuperAdmin";
import { apiFetch, post } from "@platform/api-client";
import { useAuth } from "@platform/auth";
import { Button, DataTable, Field, Input, Loading, Notice, Panel } from "@platform/ui";
import { useQuery } from "@tanstack/react-query";
import { useRef, useState } from "react";

import { HR, useAction } from "../api";
import { ErrorNote } from "../components/common";
import { passwordSchema, roleSchema, grantSchema } from "../schemas/access";

type Role = { id: string; name: string; permissions: string[] };
type Catalog = { roles: Role[]; scoped_permissions: string[]; permissions: Record<string, string> };
type Grant = { roles: string[]; permissions: string[]; expires_at: string | null };

function useCatalog() {
  return useQuery({
    queryKey: ["hrms", "roles"],
    queryFn: () => apiFetch<Catalog>(HR + "/roles/"),
  });
}

function Checks({
  items,
  selected,
  update,
}: {
  items: Record<string, string>;
  selected: string[];
  update: (values: string[]) => void;
}) {
  return (
    <div className="stack">
      {Object.entries(items).map(([key, label]) => (
        <label key={key}>
          <input
            type="checkbox"
            checked={selected.includes(key)}
            onChange={(e) =>
              update(e.target.checked ? [...selected, key] : selected.filter((x) => x !== key))
            }
          />{" "}
          {label}
        </label>
      ))}
    </div>
  );
}

export function Roles() {
  const catalog = useCatalog();
  const editor = useRef<HTMLFormElement>(null);
  const [id, setId] = useState("");
  const [name, setName] = useState("");
  const [permissions, setPermissions] = useState<string[]>([]);
  const [error, setError] = useState("");
  const save = useAction((body: unknown) => post<Role>(HR + "/roles/", body), ["roles"]);
  if (!catalog.data) return catalog.error ? <ErrorNote error={catalog.error} /> : <Loading />;
  const { roles, permissions: options } = catalog.data;
  function selectRole(role?: Role) {
    setId(role?.id ?? "");
    setName(role?.name ?? "");
    setPermissions(role?.permissions ?? []);
    save.reset();
    setError("");
    editor.current?.querySelector("input")?.focus();
  }
  return (
    <Panel title="Roles & permissions">
      <DataTable
        rows={roles}
        rowKey={(r) => r.id}
        columns={[
          { header: "Custom role", render: (r) => r.name },
          { header: "Permissions", render: (r) => r.permissions.length },
          {
            header: "Actions",
            render: (r) => (
              <Button small disabled={save.isPending} onClick={() => selectRole(r)}>
                Edit
              </Button>
            ),
          },
        ]}
      />
      <form
        ref={editor}
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          const result = roleSchema.safeParse({ id: id || undefined, name, permissions });
          if (!result.success) {
            setError(result.error.issues[0].message);
            return;
          }
          setError("");
          save.mutate(result.data, { onSuccess: (r) => setId(r.id) });
        }}
      >
        <p>
          Assign these roles under Employees, then select a person. Changes apply to everyone with
          the role.
        </p>
        <b>{id ? "Edit custom role" : "New custom role"}</b>
        <Field label="Role name">
          <Input
            value={name}
            required
            maxLength={80}
            onChange={(e) => {
              setName(e.target.value);
              save.reset();
            }}
          />
        </Field>
        <Checks
          items={options}
          selected={permissions}
          update={(values) => {
            setPermissions(values);
            save.reset();
          }}
        />
        <ErrorNote error={save.error} />
        {error && <Notice tone="bad">{error}</Notice>}
        {save.isSuccess && <Notice tone="ok">Role saved.</Notice>}
        <div>
          <Button variant="primary" type="submit" disabled={save.isPending}>
            {id ? "Save changes" : "Save role"}
          </Button>
          {id && (
            <Button disabled={save.isPending} onClick={() => selectRole()}>
              {save.isSuccess ? "New role" : "Cancel"}
            </Button>
          )}
        </div>
      </form>
    </Panel>
  );
}

export function Assignment({ id }: { id: string }) {
  const catalog = useCatalog();
  const url = HR + "/employees/" + id + "/access/";
  const current = useQuery({
    queryKey: ["hrms", "grants", id],
    queryFn: () => apiFetch<Grant>(url),
  });
  if (current.error || catalog.error) return <ErrorNote error={current.error ?? catalog.error} />;
  if (!current.data || !catalog.data) return <Loading />;
  return <><ScopedAccess id={id} roles={catalog.data.roles.filter(role => role.permissions.every(code => catalog.data.scoped_permissions.includes(code)))}/><GrantForm url={url} initial={current.data} catalog={catalog.data} /></>;
}

function GrantForm({ url, initial, catalog }: { url: string; initial: Grant; catalog: Catalog }) {
  const [roles, setRoles] = useState(initial.roles);
  const [permissions, setPermissions] = useState(initial.permissions);
  const expiry = initial.expires_at ? new Date(initial.expires_at) : null;
  const [until, setUntil] = useState(
    expiry
      ? new Date(expiry.getTime() - expiry.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
      : "",
  );
  const [error, setError] = useState("");
  const save = useAction((body: Grant) => post<Grant>(url, body), ["grants"]);
  const inherited = new Set(
    catalog.roles.filter((r) => roles.includes(r.id)).flatMap((r) => r.permissions),
  );
  return (
    <Panel title="Tenant-wide HRMS access">
      <form
        className="stack"
        onChange={() => {
          save.reset();
          setError("");
        }}
        onSubmit={(e) => {
          e.preventDefault();
          const result = grantSchema.safeParse({
            roles,
            permissions,
            expires_at: until ? new Date(until).toISOString() : null,
          });
          if (!result.success) {
            setError(result.error.issues[0].message);
            return;
          }
          save.mutate(result.data);
        }}
      >
        <p>These permissions apply across this tenant. The base login role stays active.</p>
        <b>Additional roles</b>
        {!catalog.roles.length && (
          <span>Create a role under Roles & permissions or select individual rights below.</span>
        )}
        <Checks
          items={Object.fromEntries(catalog.roles.map((r) => [r.id, r.name]))}
          selected={roles}
          update={setRoles}
        />
        {inherited.size > 0 && (
          <p>From roles: {Array.from(inherited, (x) => catalog.permissions[x]).join(", ")}</p>
        )}
        <b>Direct permissions</b>
        <Checks items={catalog.permissions} selected={permissions} update={setPermissions} />
        <Field label="Additional access expires (local time)" hint="Leave blank for no expiry.">
          <Input type="datetime-local" value={until} onChange={(e) => setUntil(e.target.value)} />
        </Field>
        {until && new Date(until).getTime() <= Date.now() && (
          <Notice tone="warn">The selected expiry has passed.</Notice>
        )}
        <ErrorNote error={save.error} />
        {error && <Notice tone="bad">{error}</Notice>}
        {save.isSuccess && <Notice tone="ok">Access saved.</Notice>}
        <div className="row">
          <Button variant="primary" type="submit" disabled={save.isPending}>
            Save access
          </Button>
          <Button
            type="button"
            variant="danger"
            disabled={save.isPending}
            onClick={() => {
              if (confirm("Revoke tenant-wide extras? Scoped roles will stay active.")) {
                save.mutate(
                  { roles: [], permissions: [], expires_at: null },
                  {
                    onSuccess: () => {
                      setRoles([]);
                      setPermissions([]);
                      setUntil("");
                      setError("");
                    },
                  },
                );
              }
            }}
          >
            Revoke tenant-wide extras
          </Button>
        </div>
      </form>
    </Panel>
  );
}

export function Password() {
  const { signOut } = useAuth();
  const [error, setError] = useState("");
  const change = useAction((body: unknown) => post(HR + "/me/password/", body));
  return (
    <Panel>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          const result = passwordSchema.safeParse(
            Object.fromEntries(new FormData(e.currentTarget)),
          );
          if (!result.success) {
            setError(result.error.issues[0].message);
            return;
          }
          setError("");
          const { current_password, new_password } = result.data;
          change.mutate({ current_password, new_password }, { onSuccess: signOut });
        }}
      >
        <p>Sign in again on all devices after changing your password.</p>
        <Field label="Current password">
          <Input required name="current_password" type="password" autoComplete="current-password" />
        </Field>
        <Field label="New password">
          <Input
            required
            minLength={8}
            name="new_password"
            type="password"
            autoComplete="new-password"
          />
        </Field>
        <Field label="Confirm new password">
          <Input required name="confirm" type="password" autoComplete="new-password" />
        </Field>
        {error && <Notice tone="bad">{error}</Notice>}
        <ErrorNote error={change.error} />
        <div>
          <Button variant="primary" type="submit" disabled={change.isPending}>
            Change password
          </Button>
        </div>
      </form>
    </Panel>
  );
}
