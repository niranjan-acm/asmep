import type { PortalMenu } from "../config/modules.config";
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
  onSelect: (value: Selection) => void;
}

export function SidebarMenu({ menu, index, expanded, active, onToggle, onSelect }: Props) {
  const [parent, icon, children] = menu;
  return (
    <li>
      <button className="pm" aria-expanded={expanded} data-i={index} onClick={onToggle}>
        <Icon name={icon} />
        <span>{parent}</span>
        <Icon name="down" className="chev" />
      </button>
      <ul className="sub" hidden={!expanded}>
        {children.map((child) => (
          <li key={child}>
            <a
              href="#"
              data-i={index}
              className={active?.parent === parent && active.child === child ? "on" : undefined}
              onClick={(event) => {
                event.preventDefault();
                onSelect({ parent, child });
              }}
            >
              {child}
            </a>
          </li>
        ))}
      </ul>
    </li>
  );
}
