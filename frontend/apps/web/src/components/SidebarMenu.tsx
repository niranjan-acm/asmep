import { Link } from "react-router-dom";
import { menuLabel, type PortalMenu, type PortalModule } from "../config/modules.config";
import { destination } from "../config/routes";
import { Icon } from "./Icon";

export interface Selection {
  parent: string;
  child: string;
}

interface Props {
  menu: PortalMenu;
  index: number;
  expanded: boolean;
  active: Selection | null;
  onToggle: () => void;
  module: PortalModule;
}

export function SidebarMenu({ menu, index, expanded, active, onToggle, module }: Props) {
  const [parent, icon, children] = menu;
  const label = menuLabel(module, parent);
  return (
    <li>
      <button className="pm" aria-controls={"menu-group-" + index} aria-expanded={expanded} data-i={index} onClick={onToggle}>
        <Icon name={icon} />
        <span>{label}</span>
        <Icon name="down" className="chev" />
      </button>
      <ul className="sub" id={"menu-group-" + index} hidden={!expanded}>
        {children.map((child) => {
          const path = destination(module, child, parent);
          const current = active?.parent === parent && active.child === child;
          return (
            <li key={child}>
              {path ? (
                <Link
                  to={path}
                  state={{ portalModule: module.name, selection: { parent, child } }}
                  data-i={index}
                  className={current ? "on" : undefined}
                  aria-current={current ? "page" : undefined}
                >
                  {child}
                </Link>
              ) : (
                <span role="link" aria-disabled="true">
                  {child} <small>Unavailable</small>
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </li>
  );
}
