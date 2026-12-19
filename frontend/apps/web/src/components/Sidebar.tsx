import { useState } from "react";
import type { PortalMenu } from "../config/modules.config";
import { Icon } from "./Icon";
import { SidebarMenu, type Selection } from "./SidebarMenu";

interface Props {
  label: string;
  menus: PortalMenu[];
  active: Selection | null;
  expanded: number;
  onToggle: (index: number) => void;
  onSelect: (value: Selection) => void;
}

export function Sidebar({ label, menus, active, expanded, onToggle, onSelect }: Props) {
  const [shown, setShown] = useState(true);
  return (
    <aside>
      <button className="grp" id="grp" aria-expanded={shown} onClick={() => setShown(!shown)}>
        <span id="gt">{label}</span> <Icon name="down" className="i" />
      </button>
      <ul id="menu" hidden={!shown}>
        {menus.map((menu, index) => (
          <SidebarMenu
            key={menu[0]}
            menu={menu}
            index={index}
            expanded={expanded === index}
            active={active}
            onToggle={() => onToggle(expanded === index ? -1 : index)}
            onSelect={onSelect}
          />
        ))}
      </ul>
    </aside>
  );
}
