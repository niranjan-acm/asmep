export const todayIso = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in the user's timezone

const dateFmt = new Intl.DateTimeFormat("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
export const fmtDate = (d: string | null) => (d ? dateFmt.format(new Date(`${d}T00:00:00`)) : "—");
export const fmtShortDate = (d: string) => new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short" }).format(new Date(`${d}T00:00:00`));
export const fmtTime = (iso: string | null) =>
  iso ? new Date(iso).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", hour12: false }) : "—";
export const fmtDuration = (m: number) => (m ? `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, "0")}m` : "—");
export const fmtRange = (a: string, b: string) => (a === b ? fmtDate(a) : `${fmtShortDate(a)} – ${fmtDate(b)}`);
export const money = (v: string | number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(Number(v));
export const monthName = (m: number) => new Date(2000, m - 1, 1).toLocaleString("en-IN", { month: "long" });
export const monthRange = (ym: string) => {
  const [y, m] = ym.split("-").map(Number);
  const last = new Date(y, m, 0).getDate();
  return { from: `${ym}-01`, to: `${ym}-${String(last).padStart(2, "0")}` };
};
export const thisMonth = () => todayIso().slice(0, 7);
// <input type="datetime-local"> value + a date -> ISO string with the browser's UTC offset applied
export const localToIso = (value: string) => new Date(value).toISOString();
export const localInput = (date: string, hhmm: string) => `${date}T${hhmm}`;
