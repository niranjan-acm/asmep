import { type ReactNode, useEffect, useRef, useState } from "react";
import { UI, type PortalModule } from "../config/modules.config";
import { Icon } from "./Icon";

export interface SwitcherProps {
  modules: PortalModule[];
  current: PortalModule;
  onSelect: (module: PortalModule) => void;
}

export function ModuleSwitcher({
  modules,
  current,
  onSelect,
  children,
}: SwitcherProps & { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const popup = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    function closeOutside(event: MouseEvent) {
      const target = event.target as Node;
      if (!popup.current?.contains(target) && !button.current?.contains(target)) setOpen(false);
    }
    document.addEventListener("click", closeOutside);
    return () => document.removeEventListener("click", closeOutside);
  }, [open]);

  return (
    <>
      <button
        className="appbtn"
        id="ab"
        aria-expanded={open}
        aria-controls="pop"
        aria-label={UI.selected + current.name}
        title={current.name}
        ref={button}
        onClick={() => setOpen(!open)}
      >
        <span className="sel" id="sel">
          <Icon name={current.icon} />
        </span>
      </button>
      {children}
      <div className="pop" id="pop" ref={popup} hidden={!open}>
        {modules.map((item, i) => (
          <button
            className="mod"
            data-i={i}
            key={item.name}
            title={item.name}
            aria-pressed={item.name === current.name}
            onClick={() => {
              onSelect(item);
              setOpen(false);
            }}
          >
            <span className="c">
              <Icon name={item.icon} />
            </span>
            {item.name}
          </button>
        ))}
      </div>
    </>
  );
}
