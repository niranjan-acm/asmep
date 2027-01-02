import { useMemo, useState, type ReactNode } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import type { Me } from "@platform/auth";
import { menuLabel, PERMS, UI, visibleModules, type PortalModule } from "../config/modules.config";
import { moduleName, routeModule, routeSelection } from "../config/routes";
import tokens from "../styles/tokens.css?inline";
import styles from "../styles/portal.css?inline";
import features from "../styles/features.css?inline";
import { useNavigation } from "./RoleSwitcher";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";
import { AssignCard } from "./AssignCard";
import { Calendar } from "./Calendar";
import { PageTitle } from "./PageTitle";
import { IconSprite } from "./Icon";
import { HrmsDashboard } from "./HrmsDashboard";
import { GlobalDashboard } from "./GlobalDashboard";
import dashboard from "../styles/dashboard.css?inline";

const preview = import.meta.env.DEV && import.meta.env.VITE_PREVIEW_AS_ROLE === "true";
const empty: PortalModule = { name: "Account", icon: "user", menus: [] };

export function AppLayout({ me, children }: { me: Me; children: ReactNode }) {
  const navigate = useNavigate();
  const location = useLocation();
  const path = location.pathname.replace(/\/+$/, "") || "/";
  const account =
    path === "/hrms/profile" || path === "/hrms/profile/details" || path === "/hrms/password";
  const [role, setRole] = useState(() =>
    preview && !me.active_assignment_id ? Object.keys(PERMS)[0] : undefined,
  );
  const navigation = useNavigation(me.active_assignment_id);
  const { manage_access, manage_hr } = me.permissions;
  const modules = useMemo(() => {
    if (me.active_assignment_id) return navigation.data ?? [];
    if (role) return visibleModules(PERMS[role].allow);
    return visibleModules(manage_access ? "*" : manage_hr ? { HRMS: "*" } : PERMS.Employee.allow);
  }, [role, manage_access, manage_hr, navigation.data, me.active_assignment_id]);

  const requested = routeModule(path);
  const selected = requested ?? location.state?.portalModule;
  const matched = modules.find((item) => moduleName(item) === selected || item.name === selected);
  const current = matched ?? modules[0] ?? empty;
  const active = routeSelection(current, path, location.state?.selection);
  const breadcrumb = active ? menuLabel(current, active.parent) : current.name;
  const [toggle, setToggle] = useState<{ key: string; index: number }>();
  const expanded =
    toggle?.key === location.key
      ? toggle.index
      : account && location.state?.expandedIndex != null
        ? location.state.expandedIndex
        : current.menus.findIndex(([parent, , children]) =>
            active ? parent === active.parent : children.length > 0,
          );
  const label = current.name + " " + UI.menu;
  const name = role ? UI.employee : me.employee?.full_name || me.user.username;

  function openModule(item?: PortalModule) {
    navigate("/", { state: { portalModule: item?.name } });
  }
  const unavailable =
    !account && me.active_assignment_id && (!modules.length || (requested && !matched));
  const message = navigation.isLoading
    ? "Loading navigation..."
    : navigation.isError
      ? "Navigation unavailable"
      : !modules.length
        ? "No menus assigned"
        : "This module is unavailable for the current role.";

  return (
    <>
      <style>{[tokens, styles, features, dashboard].join("\n")}</style>
      <IconSprite />
      <Header
        expandedIndex={expanded}
        name={name}
        modules={modules}
        current={current}
        onSelect={openModule}
      />
      <div className="shell">
        <Sidebar
          key={current.name}
          label={label}
          module={current}
          expanded={expanded}
          active={active}
          onToggle={(index) => setToggle({ key: location.key, index })}
        />
        <main>
          {unavailable ? (
            <p role="status">{message}</p>
          ) : path === "/" ? (
            <>
              {moduleName(current) === "Global" ? (
                <GlobalDashboard me={me} />
              ) : current.code === "HRMS" || current.name === "HRMS" ? (
                <HrmsDashboard me={me} module={current} />
              ) : (
                <PageTitle label={label} active={active} role={role} />
              )}
              {(role || !["Global", "HRMS"].includes(moduleName(current)) && current.code !== "HRMS") && <AssignCard
                role={role}
                onChange={(value) => {
                  setRole(value);
                  openModule();
                }}
              />}
              {!["Global", "HRMS"].includes(moduleName(current)) && current.code !== "HRMS" && <Calendar />}
            </>
          ) : (
            <div className="feature-content">
              <p className="feature-crumb">
                {account ? "Account" : breadcrumb}
              </p>
              {children}
            </div>
          )}
        </main>
      </div>
    </>
  );
}
