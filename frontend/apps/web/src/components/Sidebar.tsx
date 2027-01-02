import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import type { PortalModule } from "../config/modules.config";
import { Icon } from "./Icon";
import { SidebarMenu, type Selection } from "./SidebarMenu";

interface Props {
  label: string;
  module: PortalModule;
  active: Selection | null;
  expanded: number;
  onToggle: (index: number) => void;
}

export function Sidebar({ label, module, active, expanded, onToggle }: Props) {
  const location = useLocation();
  const toggle = useRef<HTMLButtonElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const [shown, setShown] = useState(() => !window.matchMedia("(max-width: 760px)").matches);
  const [query, setQuery] = useState("");
  const [closed, setClosed] = useState<number[]>([]);
  const term = query.trim().toLowerCase();
  function search(value: string) {
    setQuery(value);
    setClosed([]);
  }
  useEffect(() => {
    const mobile = window.matchMedia("(max-width: 760px)");
    const resize = () => setShown(!mobile.matches);
    if (mobile.matches) setShown(false);
    search("");
    mobile.addEventListener("change", resize);
    return () => mobile.removeEventListener("change", resize);
  }, [location.key]);

  const groups = module.menus.map(([parent, icon, children], index) => ({
    parent, icon, index,
    items: parent.toLowerCase().includes(term)
      ? children
      : children.filter(child => child.toLowerCase().includes(term)),
  })).filter(group => group.items.length > 0);

  return (
    <aside className="portal-sidebar" aria-label={label} onKeyDown={event => {
      if (event.key !== "Escape") return;
      if (query && shown) {
        search("");
        input.current?.focus();
      } else {
        setShown(false);
        toggle.current?.focus();
      }
    }}>
      <button ref={toggle} className="grp" id="grp" aria-expanded={shown} aria-controls="sidebar-content"
        aria-label={shown ? "Collapse " + label : "Expand " + label} onClick={() => setShown(!shown)}>
        <span id="gt">{label}</span> <Icon name="down" className="i" />
      </button>
      <div id="sidebar-content" hidden={!shown}>
        <div className="menu-search">
          <Icon name="menu-search-icon" />
          <input ref={input} type="search" aria-label={"Search " + label} placeholder="Search menu"
            value={query} onChange={event => search(event.target.value)} />
        </div>
        {!groups.length && <p role="status">{term ? "No matching items" : "No menu items"}</p>}
        <ul id="menu">
        {groups.map(({ parent, icon, index, items }) => (
          <SidebarMenu
            key={parent}
            menu={[parent, icon, items]}
            index={index}
            expanded={term ? !closed.includes(index) : expanded === index}
            active={active}
            onToggle={() => {
              if (!term) return onToggle(expanded === index ? -1 : index);
              setClosed(ids => ids.includes(index) ? ids.filter(id => id !== index) : [...ids, index]);
            }}
            module={module}
          />
        ))}
        </ul>
      </div>
    </aside>
  );
}
