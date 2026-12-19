import { useNavigate, useLocation } from "react-router-dom";
import { RoleSwitcher } from "./RoleSwitcher";
import { UI } from "../config/modules.config";
import { Icon } from "./Icon";
import { ModuleSwitcher, type SwitcherProps } from "./ModuleSwitcher";

export function Header({
  name,
  expandedIndex,
  ...props
}: SwitcherProps & { name: string; expandedIndex: number }) {
  const navigate = useNavigate();
  const location = useLocation();
  return (
    <>
      <header className="top">
        <div className="brand">
          <span className="wm">{UI.brand}</span>
          <small>{UI.tagline}</small>
        </div>
        <nav className="tabs" aria-label={UI.navigation}>
          <button
            className={location.pathname === "/" ? "tab on" : "tab"}
            type="button"
            aria-label={UI.dashboard}
            onClick={() => navigate("/", { state: { portalModule: props.current.name } })}
          >
            <Icon name="dash" />
            <span>{UI.dashboard}</span>
          </button>
        </nav>
        <div className="sp" />
        <ModuleSwitcher {...props}>
          <RoleSwitcher name={name} moduleName={props.current.name} expandedIndex={expandedIndex} />
        </ModuleSwitcher>
      </header>
      <div className="bar" />
    </>
  );
}
