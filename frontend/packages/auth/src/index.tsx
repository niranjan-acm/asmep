import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export const API_BASE: string =
  (import.meta as unknown as { env?: { VITE_API_URL?: string } }).env?.VITE_API_URL ?? "";

export const roleLabels = {
  admin: "Super Admin", hr: "Head HR", junior_hr: "Junior HR", manager: "Manager",
  department_head: "Department Head", ceo: "CEO", director: "Director", employee: "Employee",
} as const;
export type Role = keyof typeof roleLabels;
export interface MeEmployee {
  id: string; employee_code: string; full_name: string; first_name: string; last_name: string;
  work_email: string; phone: string; personal_email?: string; address?: string; profile_photo?: string | null;
  emergency_contact_name?: string; emergency_contact_phone?: string; date_of_birth?: string | null;
  department_name: string | null; designation_name: string | null; manager_name: string | null;
  date_of_joining: string; employment_type?: string; status: string;
}
export interface Me {
  active_assignment_id?: string;
  user: { id: string; username: string; role: Role };
  employee: MeEmployee | null;
  permissions: { rights: string[]; manage_access: boolean; manage_hr: boolean; approve_team_requests: boolean };
}

/* ---- tokens: sessionStorage (cleared when the tab closes) ---- */
const ACCESS = "pf.access";
const REFRESH = "pf.refresh";
const store = typeof window !== "undefined" ? window.sessionStorage : null;
export const getAccessToken = () => store?.getItem(ACCESS) ?? null;
export function setTokens(access: string, refresh?: string) {
  store?.setItem(ACCESS, access);
  if (refresh) store?.setItem(REFRESH, refresh);
}
let roleSession = 0;
export const getRoleSession = () => roleSession;
export function changeRoleSession() { roleSession += 1; }
export function clearTokens() {
  changeRoleSession();
  store?.removeItem(ACCESS);
  store?.removeItem(REFRESH);
}
export const announceLogout = () => window.dispatchEvent(new Event("pf:logout"));

let refreshing: Promise<string | null> | null = null;
export function refreshAccessToken(): Promise<string | null> {
  refreshing ??= (async () => {
    const refresh = store?.getItem(REFRESH);
    if (!refresh) return null;
    const res = await fetch(`${API_BASE}/api/v1/auth/token/refresh/`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh }),
    });
    if (store?.getItem(REFRESH) !== refresh) return null;
    if (!res.ok) return null;
    const data = (await res.json()) as { access: string; refresh?: string };
    if (store?.getItem(REFRESH) !== refresh) return null;
    setTokens(data.access, data.refresh);
    return data.access;
  })().finally(() => { refreshing = null; });
  return refreshing;
}

async function login(username: string, password: string) {
  const res = await fetch(`${API_BASE}/api/v1/auth/token/`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error("Wrong username or password.");
  const data = (await res.json()) as { access: string; refresh: string };
  setTokens(data.access, data.refresh);
}

/* ---- React context ---- */
interface AuthState { status: "loading" | "anon" | "ready"; me: Me | null }
interface AuthApi extends AuthState {
  signIn: (username: string, password: string) => Promise<void>;
  signOut: () => void;
  reload: () => Promise<void>;
}
const Ctx = createContext<AuthApi | null>(null);

export function AuthProvider({ children, loadProfile }: { children: ReactNode; loadProfile: () => Promise<Me> }) {
  const [state, setState] = useState<AuthState>({ status: "loading", me: null });

  const photo = state.me?.employee?.profile_photo;
  useEffect(() => () => {
    if (photo?.startsWith("blob:")) URL.revokeObjectURL(photo);
  }, [photo]);

  const load = useCallback(async () => {
    if (!getAccessToken() && !store?.getItem(REFRESH)) return setState({ status: "anon", me: null });
    try {
      setState({ status: "ready", me: await loadProfile() });
    } catch {
      clearTokens();
      setState({ status: "anon", me: null });
    }
  }, [loadProfile]);

  useEffect(() => {
    void load();
    const onLogout = () => setState({ status: "anon", me: null });
    window.addEventListener("pf:logout", onLogout);
    return () => window.removeEventListener("pf:logout", onLogout);
  }, [load]);

  const value = useMemo<AuthApi>(() => ({
    ...state,
    signIn: async (u, p) => { await login(u, p); await load(); },
    signOut: () => {
      const token = getAccessToken();
      if (token && state.me?.active_assignment_id) {
        void fetch(API_BASE + "/api/v1/auth/logout/", {
          method: "POST", headers: { Authorization: "Bearer " + token }, keepalive: true
        }).catch(() => undefined);
      }
      clearTokens();
      announceLogout();
    },
    reload: load,
  }), [state, load]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthApi {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth must be used inside <AuthProvider>");
  return v;
}
