import { useEffect, useId, useRef, useState, type ReactNode } from "react";

export function MasterLayout({
  title,
  tools,
  children,
}: {
  title: string;
  tools: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="global panel master">
      <div className="panel-head">
        <h1>{title}</h1>
        <div className="row">{tools}</div>
      </div>
      {children}
    </section>
  );
}
export function MasterTable({
  headers,
  children,
  onSort,
  sorted,
  ascending,
}: {
  headers: string[];
  children: ReactNode;
  onSort: (i: number) => void;
  sorted: number;
  ascending: boolean;
}) {
  return (
    <div className="gscroll">
      <table>
        <thead>
          <tr>
            {headers.map((h, i) => (
              <th
                key={i}
                aria-sort={i === sorted ? (ascending ? "ascending" : "descending") : undefined}
              >
                {i === headers.length - 1 ? (
                  h
                ) : (
                  <button className="btn-ghost" onClick={() => onSort(i)}>
                    {h}
                    {i === sorted ? (ascending ? " ↑" : " ↓") : ""}
                  </button>
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
export function MasterSummary({ total, active }: { total: number; active: number }) {
  return (
    <div className="session-counts">
      <strong>Total {total}</strong>
      <span className="badge session-state signed-in">Active {active}</span>
      <span className="badge session-state signed-out">Inactive {total - active}</span>
    </div>
  );
}
export function MasterPagination({
  count,
  page,
  size,
  go,
  resize,
}: {
  count: number;
  page: number;
  size: number;
  go: (p: number) => void;
  resize: (n: number) => void;
}) {
  const last = Math.max(1, Math.ceil(count / size));
  return (
    <footer>
      <span>
        {count ? 1 + (page - 1) * size : 0} to {Math.min(count, page * size)} of {count}
      </span>
      <label>
        Rows{" "}
        <select value={size} onChange={(e) => resize(Number(e.target.value))}>
          {[10, 25, 50, 100].map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      <button disabled={page <= 1} onClick={() => go(page - 1)}>
        Previous
      </button>
      {page} / {last}
      <button disabled={page >= last} onClick={() => go(page + 1)}>
        Next
      </button>
    </footer>
  );
}
export function SearchableSelect({
  label,
  items,
  value,
  onChange,
  required,
  disabled,
}: {
  label: string;
  items: { id: string; label: string }[];
  value: string;
  onChange: (id: string) => void;
  required?: boolean;
  disabled?: boolean;
}) {
  const id = useId();
  const [query, search] = useState("");
  const [open, show] = useState(false);
  const [index, set] = useState(0);
  const current = items.find((i) => i.id === value);
  const options = items.filter((i) => i.label.toLowerCase().includes(query.trim().toLowerCase()));
  function choose(v: string) {
    onChange(v);
    show(false);
    search("");
    set(0);
  }
  return (
    <div
      className="field master-select"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) {
          show(false);
          search("");
        }
      }}
    >
      <label htmlFor={id} className={required && !disabled ? "required-caption" : undefined}>
        {label}
      </label>
      <input
        id={id}
        role="combobox"
        autoComplete="off"
        aria-expanded={open}
        aria-controls={id + "-items"}
        placeholder={"Select " + label.toLowerCase()}
        disabled={disabled}
        required={required}
        value={open ? query : current?.label || (value ? "Unavailable" : "")}
        onFocus={() => {
          set(0);
          show(true);
        }}
        onClick={() => show(true)}
        onChange={(e) => {
          search(e.target.value);
          show(true);
          set(0);
        }}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            show(false);
            search("");
          }
          if (e.key === "Enter" && open) {
            e.preventDefault();
            if (options[index]) choose(options[index].id);
          }
          if (["ArrowDown", "ArrowUp"].includes(e.key)) {
            e.preventDefault();
            show(true);
            const next = Math.max(
              0,
              Math.min(options.length - 1, index + (e.key === "ArrowDown" ? 1 : -1)),
            );
            set(next);
            document.getElementById(id + "-" + next)?.scrollIntoView({ block: "nearest" });
          }
        }}
      />
      {open && (
        <div id={id + "-items"} role="listbox" className="master-options">
          {!required && (
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => choose("")}
            >
              None
            </button>
          )}
          {options.map((item, i) => (
            <button
              type="button"
              id={id + "-" + i}
              role="option"
              aria-selected={value === item.id}
              key={item.id}
              className={index === i ? "highlight" : ""}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => choose(item.id)}
            >
              {item.label}
            </button>
          ))}
          {!options.length && <span>No matches</span>}
        </div>
      )}
    </div>
  );
}
export function ConfirmDialog({
  message,
  onClose,
}: {
  message: string;
  onClose: (ok: boolean) => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog ref={ref} onCancel={() => onClose(false)} aria-label="Confirm action">
      <p>{message}</p>
      <footer>
        <button onClick={() => onClose(false)}>Cancel</button>
        <button className="btn-primary" onClick={() => onClose(true)}>
          Confirm
        </button>
      </footer>
    </dialog>
  );
}
