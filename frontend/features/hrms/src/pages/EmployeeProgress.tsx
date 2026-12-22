import "./employee.css";

const stages = ["Draft", "Submitted", "Approved", "Active"];

export function EmployeeProgress({ state }: { state: string }) {
  const returned = state === "returned";
  const current = returned ? 0 : stages.findIndex((stage) => stage.toLowerCase() === state);
  if (current < 0) return null;

  return (
    <ol className="emp-progress" aria-label="Profile progress">
      {stages.map((stage, index) => (
        <li
          key={stage}
          aria-current={index === current ? "step" : undefined}
          className={index < current ? "complete" : returned && index === 0 ? "returned" : ""}
        >
          <span aria-hidden="true">{index < current ? "✓" : index + 1}</span>
          {returned && index === 0 ? "Returned" : stage}
        </li>
      ))}
    </ol>
  );
}
