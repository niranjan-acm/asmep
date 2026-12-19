import { PERMS, UI } from "../config/modules.config";
import type { Selection } from "./SidebarMenu";

export function PageTitle({
  label,
  active,
  role,
}: {
  label: string;
  active: Selection | null;
  role?: string;
}) {
  return (
    <div className="pt">
      <p id="crumb">{active?.parent ?? label}</p>
      <h1 id="pt">{active?.child ?? UI.dashboard}</h1>
      {role && (
        <p id="acts">{`${UI.role}: ${role}. ${UI.actions}: ${PERMS[role].actions.join(", ")}.`}</p>
      )}
    </div>
  );
}
