import { byCode } from "../config/masters";
import { useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router-dom";
import accountStyles from "../styles/account.css?inline";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch, post } from "@platform/api-client";
import { changeRoleSession, setTokens, roleLabels, useAuth } from "@platform/auth";
import type { PortalModule } from "../config/modules.config";

interface Assignment {
  assignment_id: string;
  name: string;
  scope: string;
  scope_code?: string | null;
  scope_label?: string;
}
interface Roles {
  active_assignment_id: string;
  roles: Assignment[];
}
export interface Navigation {
  modules: {
    name: string;
    icon: string;
    code?: string;
    menus: {
      id: string;
      menuCode?: string;
      subMenuCodes?: string[];
      subMenuIds: string[];
      label: string;
      icon: string;
      subMenus: string[];
    }[];
  }[];
  actions: Record<string, string[]>;
}

export function useNavigation(assignment?: string) {
  const { me } = useAuth();

  return useQuery({
    enabled: Boolean(assignment),
    queryKey: ["navigation", assignment],
    queryFn: ({ signal }) => apiFetch<Navigation>("/api/access/navigation/", { signal }),
    select: (data): PortalModule[] =>
      data.modules.map((item) => {
        const menus = item.menus.map((menu) => {
          if (item.code !== "HRMS" || menu.menuCode !== "core-master-setup") return menu;
          const keep = menu.subMenus
            .map((label, i) => ({ label, code: menu.subMenuCodes?.[i] || "" }))
            .filter((x) => !byCode.has(x.code) || me?.permissions.manage_hr);
          return {
            ...menu,
            subMenus: keep.map((x) => x.label),
            subMenuCodes: keep.map((x) => x.code),
          };
        });
        return {
          ...item,
          routes: menus.map((menu) => menu.subMenuCodes || []),
          menus: menus.map((menu) => [menu.label, menu.icon, menu.subMenus]),
        };
      }),
  });
}

function scopeText(role: Assignment) {
  const label = role.scope_label || (role.scope === "self" ? "Self Service" : role.scope);
  return role.scope_code ? role.scope_code + " | " + label : label;
}

const icons = {
  down: "m6 9 6 6 6-6",
  check: "m5 12 4 4 10-10",
  profile: "M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2 M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
  lock: "M6 10h12a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1 M8 10V7a4 4 0 0 1 8 0v3 M12 14v3",
  exit: "M10 4H5v16h5 M10 12h11m-5-5 5 5-5 5",
};

function Mark({ icon }: { icon: keyof typeof icons }) {
  return (
    <svg
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={icons[icon]} />
    </svg>
  );
}

export function RoleSwitcher({
  name,
  moduleName,
  expandedIndex,
}: {
  name: string;
  moduleName: string;
  expandedIndex: number;
}) {
  const { me, signOut } = useAuth();
  const cache = useQueryClient();
  const active = me?.active_assignment_id;
  const [open, setOpen] = useState(false);
  const [failedPhoto, setFailedPhoto] = useState<string>();
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const id = useId();

  useEffect(() => {
    if (!open) return;
    function outside(event: Event) {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    }
    function escape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        trigger.current?.focus();
      }
    }
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  const roles = useQuery({
    enabled: Boolean(active),
    queryKey: ["my-roles", active],
    queryFn: ({ signal }) => apiFetch<Roles>("/api/access/my-roles/", { signal }),
  });
  const change = useMutation({
    mutationFn: (assignment_id: string) =>
      post<{ access: string; refresh: string }>("/api/access/switch-role/", { assignment_id }),
    onSuccess: async (pair) => {
      changeRoleSession();
      setTokens(pair.access, pair.refresh);
      await cache.cancelQueries();
      cache.clear();
      window.location.replace("/");
    },
  });
  if (!me) return null;
  const display = name || me.employee?.full_name || me.user.username;
  const photo = me.employee?.profile_photo;
  const current = roles.data?.roles.find((r) => r.assignment_id === active);
  const caption = change.isPending
    ? "Switching..."
    : (current?.name ??
      (active ? (roles.isError ? "Role unavailable" : "Loading...") : roleLabels[me.user.role]));
  const initials = display
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();
  const avatar = (
    <span className="account-avatar" aria-hidden="true">
      {photo && photo !== failedPhoto ? (
        <img src={photo} alt="" onError={() => setFailedPhoto(photo)} />
      ) : (
        initials
      )}
    </span>
  );
  return (
    <div className="account-control" ref={root}>
      <style>{accountStyles}</style>
      <button
        className="account-trigger"
        type="button"
        ref={trigger}
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        aria-label={display + ", " + caption + ", account menu"}
        onClick={() => setOpen(!open)}
      >
        <span className="account-caption">
          <strong>{display}</strong>
          <small>{caption}</small>
        </span>
        {avatar}
        <Mark icon="down" />
      </button>
      {open && (
        <section className="account-panel" id={id} aria-label="Account">
          <div className="account-summary">
            {avatar}
            <div>
              <strong>{display}</strong>
              <small>{me.employee?.work_email || me.user.username}</small>
            </div>
          </div>
          {active && (
            <div className="account-roles" role="group" aria-label="Switch role">
              <div className="account-heading">Switch role</div>
              {roles.isLoading && <small role="status">Loading roles...</small>}
              {roles.isError && (
                <button type="button" onClick={() => void roles.refetch()}>
                  Retry loading roles
                </button>
              )}
              {roles.data?.roles.map((role) => {
                const selected = role.assignment_id === active;
                return (
                  <button
                    type="button"
                    key={role.assignment_id}
                    aria-pressed={selected}
                    disabled={change.isPending}
                    onClick={() => {
                      if (!selected) change.mutate(role.assignment_id);
                    }}
                  >
                    <span className="account-dot" aria-hidden="true" />
                    <span>
                      <strong>{role.name}</strong>
                      <small>
                        {change.isPending && change.variables === role.assignment_id
                          ? "Switching..."
                          : scopeText(role)}
                      </small>
                    </span>
                    {selected && (
                      <span className="account-check">
                        <Mark icon="check" />
                      </span>
                    )}
                  </button>
                );
              })}
              {change.isError && (
                <small role="alert">Could not switch roles. Please try again.</small>
              )}
            </div>
          )}
          <div className="account-links">
            {me.employee && (
              <Link
                state={{ portalModule: moduleName, expandedIndex }}
                to="/hrms/profile"
                onClick={() => setOpen(false)}
              >
                <Mark icon="profile" />
                My Profile
              </Link>
            )}
            <Link
              state={{ portalModule: moduleName, expandedIndex }}
              to="/hrms/password"
              onClick={() => setOpen(false)}
            >
              <Mark icon="lock" />
              Change Password
            </Link>
            <button type="button" disabled={change.isPending} onClick={signOut}>
              <Mark icon="exit" />
              Sign Out
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
