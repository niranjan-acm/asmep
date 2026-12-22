import { useLocation, useNavigate } from "react-router-dom";
import { apiFetch, patch } from "@platform/api-client";
import { useAuth } from "@platform/auth";
import { Button, Field, Input, Notice, Panel, StatusBadge, Textarea } from "@platform/ui";
import { useEffect, useState, type FormEvent } from "react";

import { HR, useAction } from "../api";
import { ErrorNote, NeedsProfile, useAccess } from "../components/common";
import { fmtDate } from "../format";

export function MyProfile() {
  const { employee } = useAccess();
  const navigate = useNavigate();
  const location = useLocation();
  function goBack() {
    if (location.key === "default") navigate("/", { replace: true });
    else navigate(-1);
  }
  const { reload } = useAuth();
  const [phone, setPhone] = useState(employee?.phone ?? "");
  const [personalEmail, setPersonalEmail] = useState(employee?.personal_email ?? "");
  const [failedPhoto, setFailedPhoto] = useState<string>();
  const [address, setAddress] = useState(employee?.address ?? "");
  const [ecName, setEcName] = useState(employee?.emergency_contact_name ?? "");
  const [ecPhone, setEcPhone] = useState(employee?.emergency_contact_phone ?? "");
  const [saved, setSaved] = useState(false);
  const [photoPreview, setPhotoPreview] = useState<string | null>(null);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const save = useAction((v: object) => patch(`${HR}/me/`, v), ["me"]);
  const uploadPhoto = useAction(
    (file: File) => {
      const body = new FormData();
      body.set("photo", file);
      return apiFetch(`${HR}/me/photo/`, { method: "POST", body });
    },
    ["me"],
  );
  const removePhoto = useAction(() => apiFetch(`${HR}/me/photo/`, { method: "DELETE" }), ["me"]);

  const photoUrl = employee?.profile_photo;
  useEffect(
    () => () => {
      if (photoPreview) URL.revokeObjectURL(photoPreview);
    },
    [photoPreview],
  );

  function submit(e: FormEvent) {
    e.preventDefault();
    setSaved(false);
    save.mutate(
      {
        phone,
        personal_email: personalEmail,
        address,
        emergency_contact_name: ecName,
        emergency_contact_phone: ecPhone,
      },
      {
        onSuccess: () => {
          setSaved(true);
          void reload();
        },
      },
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
      onError: (error) => {
        setPhotoPreview(null);
        setPhotoError(error instanceof Error ? error.message : "Upload failed.");
      },
    });
  }

  if (!employee) return <NeedsProfile>{null}</NeedsProfile>;

  const initials = employee.full_name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();
  const photo = photoPreview || photoUrl;
  const photoBusy = uploadPhoto.isPending || removePhoto.isPending;
  const details = [
    ["Name", employee.full_name],
    ["Employee code", employee.employee_code],
    ["Department", employee.department_name],
    ["Designation", employee.designation_name],
    ["Work email", employee.work_email],
    ["Reports to", employee.manager_name],
    ["Joined", employee.date_of_joining && fmtDate(employee.date_of_joining)],
    ["Employment type", employee.employment_type?.replace(/[_-]/g, " ")],
  ];

  return (
    <section className="panel compact-profile" aria-labelledby="profile-title">
      <header className="profile-heading">
        <h1 id="profile-title">My Profile</h1>
        <Button type="button" onClick={() => navigate("/hrms/profile/details")}>
          Profile details
        </Button>
        <Button onClick={goBack} type="button">
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M20 12H4m7-7-7 7 7 7" />
          </svg>
          Back
        </Button>
      </header>
      <section className="profile-identity" aria-label="Employee summary">
        <div className="profile-photo-preview">
          {photo && photo !== failedPhoto ? (
            <img src={photo} alt="" onError={() => setFailedPhoto(photo)} />
          ) : (
            <span aria-hidden="true">{initials}</span>
          )}
        </div>
        <div className="profile-name">
          <div>
            <strong>{employee.full_name}</strong>
            <StatusBadge status={employee.status} />
          </div>
          <p>
            {[employee.employee_code, employee.designation_name, employee.department_name]
              .filter(Boolean)
              .join(" · ")}
          </p>
        </div>
        <div className="profile-upload">
          <div className="profile-photo-actions">
            <label className="btn" htmlFor="profile-photo-input">
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M3 7h4l2-3h6l2 3h4v13H3z" />
                <circle cx="12" cy="13" r="4" />
              </svg>
              {uploadPhoto.isPending ? "Uploading..." : photo ? "Change photo" : "Choose photo"}
            </label>
            <input
              id="profile-photo-input"
              className="profile-photo-actions-input"
              type="file"
              aria-describedby="photo-help"
              disabled={photoBusy}
              accept="image/jpeg,image/png,image/webp"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) uploadSelected(file);
                event.target.value = "";
              }}
            />
            {photo && (
              <Button
                disabled={photoBusy}
                onClick={() =>
                  removePhoto.mutate(undefined, {
                    onSuccess: () => {
                      setPhotoPreview(null);
                      setPhotoError(null);
                      void reload();
                    },
                  })
                }
              >
                {removePhoto.isPending ? "Removing..." : "Remove"}
              </Button>
            )}
          </div>
          <small id="photo-help">JPG, PNG or WebP · Max 5 MB</small>
        </div>
      </section>
      {photoError && <Notice tone="bad">{photoError}</Notice>}
      <ErrorNote error={removePhoto.error} />

      <div className="profile-columns">
        <Panel title="Employment details" actions={<span className="muted">Managed by HR</span>}>
          <dl className="profile-grid">
            {details.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value || "Not provided"}</dd>
              </div>
            ))}
            <div>
              <dt>Status</dt>
              <dd>
                <StatusBadge status={employee.status} />
              </dd>
            </div>
          </dl>
        </Panel>

        <Panel title="Contact details">
          <form
            id="contact-form"
            className="profile-grid"
            onSubmit={submit}
            onChange={() => setSaved(false)}
          >
            <Field label="Phone">
              <Input
                type="tel"
                autoComplete="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </Field>
            <Field label="Personal email">
              <Input
                type="email"
                autoComplete="email"
                value={personalEmail}
                onChange={(e) => setPersonalEmail(e.target.value)}
              />
            </Field>
            <Field label="Address">
              <Textarea
                rows={2}
                autoComplete="street-address"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
            </Field>
            <div className="profile-emergency">
              <Field label="Emergency contact">
                <Input value={ecName} onChange={(e) => setEcName(e.target.value)} />
              </Field>
              <Field label="Emergency phone">
                <Input type="tel" value={ecPhone} onChange={(e) => setEcPhone(e.target.value)} />
              </Field>
            </div>
            <ErrorNote error={save.error} />
            {saved && <Notice tone="ok">Profile saved.</Notice>}
            <Button variant="primary" type="submit" disabled={save.isPending}>
              {save.isPending ? "Saving..." : "Save Changes"}
            </Button>
          </form>
        </Panel>
      </div>
    </section>
  );
}
