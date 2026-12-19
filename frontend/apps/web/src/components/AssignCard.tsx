import { PERMS, UI } from "../config/modules.config";

export function AssignCard({
  role,
  onChange,
}: {
  role?: string;
  onChange: (role: string) => void;
}) {
  return (
    <section className="card assign">
      <label htmlFor="as">{UI.assign}</label>
      <select id="as">
        {UI.assignments.map((item) => (
          <option key={item}>{item}</option>
        ))}
      </select>
      {role && (
        <>
          <label htmlFor="role">{UI.preview}</label>
          <select id="role" value={role} onChange={(event) => onChange(event.target.value)}>
            {Object.keys(PERMS).map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </>
      )}
    </section>
  );
}
