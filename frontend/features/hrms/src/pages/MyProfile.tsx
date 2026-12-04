import { patch } from "@platform/api-client";
import { useAuth } from "@platform/auth";
import { Button, Field, Input, Notice, PageHeader, Panel, StatusBadge, Textarea } from "@platform/ui";
import { useState, type FormEvent } from "react";

import { HR, useAction } from "../api";
import { ErrorNote, NeedsProfile, useAccess } from "../components/common";
import { fmtDate } from "../format";

export function MyProfile() {
  const { employee } = useAccess();
  const { reload } = useAuth();
  const [phone, setPhone] = useState(employee?.phone ?? "");
  const [address, setAddress] = useState(employee?.address ?? "");
  const [ecName, setEcName] = useState(employee?.emergency_contact_name ?? "");
  const [ecPhone, setEcPhone] = useState(employee?.emergency_contact_phone ?? "");
  const [saved, setSaved] = useState(false);
  const save = useAction((v: object) => patch(`${HR}/me/`, v), ["me"]);

  function submit(e: FormEvent) {
    e.preventDefault();
    setSaved(false);
    save.mutate(
      { phone, address, emergency_contact_name: ecName, emergency_contact_phone: ecPhone },
      { onSuccess: () => { setSaved(true); void reload(); } },
    );
  }

  return (
    <div className="stack">
      <PageHeader title="Profile" subtitle="Your details. Contact HR to change anything marked as managed by HR." />
      <NeedsProfile>
        {employee && (
          <div className="grid-2">
            <Panel title="Employment">
              <dl className="kv">
                <dt>Name</dt><dd>{employee.full_name}</dd>
                <dt>Employee code</dt><dd>{employee.employee_code}</dd>
                <dt>Work email</dt><dd>{employee.work_email || "—"}</dd>
                <dt>Department</dt><dd>{employee.department_name ?? "—"}</dd>
                <dt>Designation</dt><dd>{employee.designation_name ?? "—"}</dd>
                <dt>Reports to</dt><dd>{employee.manager_name ?? "—"}</dd>
                <dt>Joined</dt><dd>{fmtDate(employee.date_of_joining)}</dd>
                <dt>Status</dt><dd><StatusBadge status={employee.status} /></dd>
              </dl>
            </Panel>
            <Panel title="Contact details">
              <form className="stack" onSubmit={submit}>
                <ErrorNote error={save.error} />
                {saved && <Notice tone="ok">Profile saved.</Notice>}
                <Field label="Phone"><Input value={phone} onChange={(e) => setPhone(e.target.value)} /></Field>
                <Field label="Address"><Textarea value={address} onChange={(e) => setAddress(e.target.value)} /></Field>
                <div className="grid-form">
                  <Field label="Emergency contact"><Input value={ecName} onChange={(e) => setEcName(e.target.value)} /></Field>
                  <Field label="Emergency phone"><Input value={ecPhone} onChange={(e) => setEcPhone(e.target.value)} /></Field>
                </div>
                <div><Button variant="primary" type="submit" disabled={save.isPending}>Save changes</Button></div>
              </form>
            </Panel>
          </div>
        )}
      </NeedsProfile>
    </div>
  );
}
