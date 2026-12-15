import { apiFetch, patch } from "@platform/api-client";
import { API_BASE, useAuth } from "@platform/auth";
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
  const [photoPreview, setPhotoPreview] = useState<string | null>(null);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const save = useAction((v: object) => patch(`${HR}/me/`, v), ["me"]);
  const uploadPhoto = useAction((file: File) => {
    const body = new FormData();
    body.set("photo", file);
    return apiFetch(`${HR}/me/photo/`, { method: "POST", body });
  }, ["me"]);
  const removePhoto = useAction(() => apiFetch(`${HR}/me/photo/`, { method: "DELETE" }), ["me"]);

  const photoUrl = employee?.profile_photo
    ? employee.profile_photo.startsWith("http")
      ? employee.profile_photo
      : `${API_BASE}${employee.profile_photo}`
    : null;

  function submit(e: FormEvent) {
    e.preventDefault();
    setSaved(false);
    save.mutate(
      { phone, address, emergency_contact_name: ecName, emergency_contact_phone: ecPhone },
      { onSuccess: () => { setSaved(true); void reload(); } },
    );
  }

  function uploadSelected(file: File) {
    setPhotoError(null);
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setPhotoError("Choose a JPG, PNG, or WebP image.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setPhotoError("Photo must be 5 MB or smaller.");
      return;
    }
    setPhotoPreview(URL.createObjectURL(file));
    uploadPhoto.mutate(file, {
      onSuccess: () => void reload(),
      onError: (error) => setPhotoError(error instanceof Error ? error.message : "Upload failed."),
    });
  }

  return (
    <div className="stack">
      <PageHeader title="Profile" subtitle="Your details. Contact HR to change anything marked as managed by HR." />
      <NeedsProfile>
        {employee && (
          <>
            <Panel title="Profile photo">
              <div className="row">
                <div className="profile-photo-preview">
                  {photoPreview || photoUrl
                    ? <img src={photoPreview ?? photoUrl ?? undefined} alt="Profile" onError={(event) => { event.currentTarget.style.display = "none"; }} />
                    : <span>{employee.full_name.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase()}</span>}
                </div>
                <div className="stack">
                  <div className="profile-photo-actions">
                    <label className="btn btn-primary" htmlFor="profile-photo-input">Choose photo</label>
                    <input
                      id="profile-photo-input"
                      className="profile-photo-actions-input"
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={(event) => {
                        const file = event.target.files?.[0];
                        if (file) uploadSelected(file);
                        event.target.value = "";
                      }}
                    />
                    {(photoPreview || employee.profile_photo) && (
                      <Button
                        variant="danger"
                        onClick={() => removePhoto.mutate(undefined, {
                          onSuccess: () => { setPhotoPreview(null); void reload(); },
                        })}
                        disabled={removePhoto.isPending}
                      >
                        Remove
                      </Button>
                    )}
                  </div>
                  {photoError && <Notice tone="bad">{photoError}</Notice>}
                  {uploadPhoto.isPending && <Notice tone="info">Uploading photo…</Notice>}
                  <p className="muted">JPG, PNG, or WebP. Maximum 5 MB.</p>
                </div>
              </div>
            </Panel>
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
          </>
        )}
      </NeedsProfile>
    </div>
  );
}
