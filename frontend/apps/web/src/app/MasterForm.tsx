import { DateControl } from "@platform/ui";
import { useEffect, useState } from "react";
import { SearchableSelect } from "@platform/ui/src/MasterControls";
import { defaults, fieldsFor, isLink, display, type Row, type Master } from "../config/masters";

export function MasterForm({
  master,
  row,
  view,
  links,
  busy,
  save,
  close,
  dirty,
}: {
  master: Master;
  row?: Row;
  view: boolean;
  links: Record<string, Row[]>;
  busy: boolean;
  save: (data: Record<string, unknown>) => void;
  close: () => void;
  dirty: (v: boolean) => void;
}) {
  const fields = fieldsFor(master);
  const [values, set] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      fields.map((f) => [
        f.key,
        Array.isArray(row?.[f.key])
          ? String(row?.[f.key])
          : String(
              row?.[f.key] ??
                (row
                  ? ""
                  : (defaults[f.key] ??
                    (f.type === "check" ? "false" : f.type === "days" ? "6" : ""))),
            ),
      ]),
    ),
  );
  const [changed, mark] = useState(false);
  useEffect(() => {
    if (!changed) return;
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = true;
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [changed]);
  function change(key: string, value: string) {
    const data = { ...values, [key]: value };
    if (key === "company" || key === "company_id")
      for (const f of fields) if (isLink(f) && key !== f.key) data[f.key] = "";
    if (key === "branch") data.project_id = "";
    set(data);
    mark(true);
    dirty(true);
  }
  const company = values.company || values.company_id;
  const [error, fail] = useState("");
  return (
    <form
      className="panel-body stack"
      onSubmit={(e) => {
        e.preventDefault();
        if (view || busy) return;
        const payload: Record<string, unknown> = {};
        for (const f of fields) {
          const key = f.key,
            value = values[key].trim();
          if (f.required && !value) {
            fail(f.label + " is required.");
            return;
          }
          if (row && String(row[key] ?? "") === value) continue;
          payload[key] =
            f.type === "check"
              ? value === "true"
              : f.type === "days"
                ? value.split(",").filter(Boolean).map(Number)
                : f.type === "extensions"
                  ? value
                      .split(",")
                      .map((v) => v.trim())
                      .filter(Boolean)
                  : !value && (isLink(f) || ["date", "coordinate", "number"].includes(f.type))
                    ? null
                    : f.type === "number"
                      ? Number(value)
                      : value;
        }
        fail("");
        save(payload);
      }}
    >
      {error && <p role="alert">{error}</p>}
      <fieldset className="grid-form" disabled={busy || view}>
        {fields.map((f) => {
          const { key, type, required } = f;
          const label = master[1] === "companies" && key === "name" ? "Display name" : f.label;
          const value = values[key];
          const props = {
            name: key,
            value,
            required,
            onChange: (e: { target: { value: string } }) => change(key, e.target.value),
          };
          if (isLink(f)) {
            const items = (links[type] || []).filter(
              (r) =>
                r.id === value ||
                (r.is_active !== false &&
                  r.id !== row?.id &&
                  !["resigned", "terminated"].includes(String(r.status)) &&
                  (type === "companies" ||
                    !company ||
                    String(r.company || r.company_id) === company) &&
                  (type !== "projects" || !r.branch_id || r.branch_id === values.branch)),
            );
            const locked = !!row?.[key] && ["company", "company_id", "branch_id"].includes(key);
            return (
              <SearchableSelect
                key={key}
                label={label}
                required={required}
                disabled={view || busy || locked}
                items={items.map((r) => ({ id: r.id, label: display(r, type) }))}
                value={value}
                onChange={(v) => change(key, v)}
              />
            );
          }
          if (type === "check")
            return (
              <label className="check" key={key}>
                <input
                  type="checkbox"
                  name={key}
                  checked={value === "true"}
                  onChange={(e) => change(key, String(e.target.checked))}
                />
                {label}
              </label>
            );
          if (type === "days")
            return (
              <div key={key} className="field master-wide">
                {label}
                <div className="row">
                  {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day, i) => {
                    const days = value.split(",").filter(Boolean);
                    return (
                      <label key={day} className="check">
                        <input
                          type="checkbox"
                          checked={days.includes(String(i))}
                          onChange={(e) =>
                            change(
                              key,
                              (e.target.checked
                                ? [...days, String(i)]
                                : days.filter((d) => d !== String(i))
                              )
                                .sort()
                                .join(","),
                            )
                          }
                        />
                        {day}
                      </label>
                    );
                  })}
                </div>
              </div>
            );
          const numeric = type === "coordinate" || type === "number";
          return (
            <label className={"field " + (type === "area" ? "master-wide" : "")} key={key}>
              <span className={required && !view ? "required-caption" : undefined}>{label}</span>
              {type === "choice" ? (
                <select {...props}>
                  {f.extra?.split(",").map((o) => (
                    <option key={o} value={o}>
                      {o.replaceAll("_", " ")}
                    </option>
                  ))}
                </select>
              ) : type === "area" ? (
                <textarea {...props} />
              ) : (
                <DateControl
                  {...props}
                  maxLength={Number(type) || undefined}
                  type={
                    numeric
                      ? "number"
                      : ["email", "tel", "date", "url"].includes(type)
                        ? type
                        : "text"
                  }
                  step={type === "coordinate" ? "0.000001" : undefined}
                  min={type === "number" ? f.extra : undefined}
                />
              )}
            </label>
          );
        })}
      </fieldset>
      {!view && (
        <footer>
          <button type="button" disabled={busy} onClick={close}>
            Cancel
          </button>
          <button className="btn-primary" disabled={busy}>
            {busy ? "Saving..." : row ? "Save changes" : "Create " + master[3]}
          </button>
        </footer>
      )}
    </form>
  );
}
