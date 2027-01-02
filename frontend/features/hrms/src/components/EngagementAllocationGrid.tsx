import { Field, Input } from "@platform/ui";
import { money } from "../format";

export function EngagementAllocationGrid({ start, amount, value, update }: {
  start: string; amount: number; value: string; update: (value: string) => void;
}) {
  const parts = value ? value.split(",") : Array<string>(12).fill("0");
  const first = new Date(start + "T00:00:00");
  const sum = parts.reduce((acc, part) => acc + Math.round(Number(part) * 100), 0);
  return (
    <div style={{ gridColumn: "1 / -1" }}>
      <p>Allocated {money(sum / 100)} of {money(amount)} · Remaining {money((Math.round(amount * 100) - sum) / 100)}</p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(140px,1fr))", gap: 12 }}>
        {parts.map((part, i) => (
          <Field key={i} label={new Date(first.getFullYear(), first.getMonth() + i, 1)
            .toLocaleString("en-IN", { month: "short", year: "numeric" })}>
            <Input type="number" min={0} step="0.01" required value={part}
              onChange={e => update(parts.map((p, j) => j === i ? e.target.value : p).join(","))} />
          </Field>
        ))}
      </div>
    </div>
  );
}
