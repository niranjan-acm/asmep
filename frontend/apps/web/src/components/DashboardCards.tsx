import type { ReactNode } from "react";

export function Metric({ title, value, detail, badge, progress }: {
  title: string; value: ReactNode; detail: ReactNode; badge?: ReactNode; progress?: number;
}) {
  return <article className="db-metric">
    <span>{title}</span>
    <strong>{value ?? "—"}</strong>
    {progress != null && <progress aria-label={title} max={100} value={progress} />}
    <span>{detail}</span>
    {badge && <b>{badge}</b>}
  </article>;
}

export function Panel({ title, action, children }: {
  title: string; action?: ReactNode; children: ReactNode;
}) {
  return <section className="db-panel">
    <div className="db-line"><h2>{title}</h2>{action}</div>
    {children}
  </section>;
}
