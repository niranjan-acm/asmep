import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

import { DateControl } from "./DateControl";
export { localDay, DateControl, displayDate, displayTimestamp } from "./DateControl";

/* ---------- Button ---------- */
type Variant = "primary" | "secondary" | "ghost" | "danger";
export function Button({
  variant = "secondary", small, className = "", ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; small?: boolean }) {
  const v = variant === "secondary" ? "" : `btn-${variant}`;
  return <button type="button" {...rest} className={`btn ${v} ${small ? "btn-sm" : ""} ${className}`} />;
}

/* ---------- Badge ---------- */
export type Tone = "neutral" | "ok" | "warn" | "bad" | "info";
export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}><i />{children}</span>;
}
const TONES: Record<string, Tone> = {
  approved: "ok", published: "ok", present: "ok", active: "ok", hired: "ok", open: "info", offered: "info",
  pending: "warn", late: "warn", draft: "warn", incomplete: "warn", half_day: "warn", probation: "warn", on_notice: "warn",
  screening: "info", interview: "info", applied: "neutral", on_leave: "info",
  rejected: "bad", absent: "bad", terminated: "bad", resigned: "bad", cancelled: "neutral", closed: "neutral",
};
export function StatusBadge({ status }: { status: string }) {
  const label = status.replace(/_/g, " ");
  return <Badge tone={TONES[status] ?? "neutral"}>{label.charAt(0).toUpperCase() + label.slice(1)}</Badge>;
}

/* ---------- Layout ---------- */
export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="page-head">
      <div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>
      {actions && <div className="row">{actions}</div>}
    </div>
  );
}
export function Panel({ title, actions, flush, children }: { title?: string; actions?: ReactNode; flush?: boolean; children: ReactNode }) {
  return (
    <section className="panel">
      {title && <header className="panel-head"><h2>{title}</h2>{actions}</header>}
      <div className={`panel-body ${flush ? "flush" : ""}`}>{children}</div>
    </section>
  );
}
export function Notice({ tone = "info", children }: { tone?: "bad" | "ok" | "info" | "warn"; children: ReactNode }) {
  return <div role={tone === "bad" ? "alert" : "status"} className={`notice notice-${tone}`}>{children}</div>;
}
export function Empty({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return <div className="empty"><strong>{title}</strong>{hint && <span>{hint}</span>}{action}</div>;
}
export const Loading = () => <p className="muted" role="status">Loading…</p>;

/* ---------- Forms ---------- */
export function Field({ label, hint, error, children, showRequiredMark }: { label: string; showRequiredMark?: boolean; hint?: string; error?: string | null; children: ReactNode }) {
  return (
    <label className="field">
      <span className={showRequiredMark ? "field-label required-caption" : "field-label"}>{label}</span>
      {children}
      {hint && <span className="field-hint">{hint}</span>}
      {error && <span className="field-error">{error}</span>}
    </label>
  );
}
export const Input = (p: InputHTMLAttributes<HTMLInputElement>) => <DateControl {...p} className={`control ${p.className ?? ""}`} />;
export const Select = (p: SelectHTMLAttributes<HTMLSelectElement>) => <select {...p} className={`control ${p.className ?? ""}`} />;
export const Textarea = (p: TextareaHTMLAttributes<HTMLTextAreaElement>) => <textarea {...p} className={`control ${p.className ?? ""}`} />;
export function Check({ label, ...rest }: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return <label className="check"><input type="checkbox" {...rest} />{label}</label>;
}

/* ---------- Table ---------- */
export interface Column<T> { header: string; render: (row: T) => ReactNode; numeric?: boolean }
export function DataTable<T>({
  columns, rows, rowKey, empty, onRowClick,
}: { columns: Column<T>[]; rows: T[]; rowKey: (r: T) => string; empty?: ReactNode; onRowClick?: (r: T) => void }) {
  if (rows.length === 0) return <>{empty ?? <Empty title="Nothing here yet" />}</>;
  return (
    <div className="table-wrap">
      <table className="table">
        <thead><tr>{columns.map((c) => <th key={c.header} className={c.numeric ? "num" : ""}>{c.header}</th>)}</tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={rowKey(r)} className={onRowClick ? "clickable" : ""} onClick={onRowClick ? () => onRowClick(r) : undefined}>
              {columns.map((c) => <td key={c.header} className={c.numeric ? "num" : ""}>{c.render(r)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ---------- Tabs ---------- */
export function Tabs<V extends string>({ value, onChange, items }: { value: V; onChange: (v: V) => void; items: { value: V; label: string }[] }) {
  return (
    <div className="tabs" role="tablist">
      {items.map((i) => (
        <button key={i.value} type="button" role="tab" aria-selected={i.value === value} onClick={() => onChange(i.value)}>{i.label}</button>
      ))}
    </div>
  );
}

/* ---------- Ruler: a leave balance drawn as a measuring scale (1 tick = 1 day) ---------- */
export function BalanceRuler({ label, total, used, pending }: { label: string; total: number; used: number; pending: number }) {
  const ticks = Math.max(1, Math.min(40, Math.ceil(total)));
  const usedT = Math.min(ticks, Math.round(used));
  const pendT = Math.min(ticks - usedT, Math.round(pending));
  const available = total - used - pending;
  return (
    <div className="ruler">
      <div className="ruler-head">
        <strong>{label}</strong>
        <span><b>{available}</b> <span className="muted">of {total} days available</span></span>
      </div>
      <div className="ruler-scale" role="img" aria-label={`${label}: ${available} of ${total} days available, ${used} used, ${pending} pending`}>
        {Array.from({ length: ticks }, (_, i) => (
          <span key={i} className={`tick ${i % 5 === 0 ? "major" : ""} ${i < usedT ? "used" : i < usedT + pendT ? "pending" : "free"}`} />
        ))}
      </div>
      <div className="ruler-legend">
        <span>{used} used</span>{pending > 0 && <span>{pending} awaiting approval</span>}
      </div>
    </div>
  );
}
