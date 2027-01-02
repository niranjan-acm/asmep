import type { Result } from "../schemas/exitManagement";
import { money } from "../format";

export function SettlementBreakdown({ items }: { items: NonNullable<Result["items"]> }) {
  if (!items.length) return <p>No applicable amounts.</p>;
  return <table>
    <thead><tr><th>Component</th><th>Direction</th><th>Amount</th></tr></thead>
    <tbody>{items.map((line, i) => <tr key={i}>
      <td>{line.title}</td><td>{line.direction}</td><td>{money(line.amount)}</td>
    </tr>)}</tbody>
  </table>;
}
