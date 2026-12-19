import { apiFetch } from "@platform/api-client";

export const pages = {
  roles: "Roles",
  "role-hierarchy": "Role Hierarchy",
  users: "Users",
  "user-roles": "User Role Mapping",
  modules: "Module Master",
  menus: "Menu Master",
  "sub-menus": "Sub Menu Master",
  "module-permission": "Module Permission",
  "menu-permission": "Menu Permission",
  "action-permission": "Action Permission",
  sessions: "Sessions",
  audit: "Audit history",
};
export type Page = keyof typeof pages;
export type Entry = { id: string; [field: string]: string | number | boolean | null };
export type Data = Record<string, Entry[]>;
export type Save = (json: Partial<Entry>, id?: string) => void;
export const scopes: Record<string, string> = {
  company: "hrms/companies",
  branch: "hrms/branches",
  department: "hrms/departments",
  project: "pmg/projects",
};
export const base = "/api/access/";
export async function rows(key: string, signal: AbortSignal, page?: number, target?: string) {
  const path = scopes[key] ? "/api/v1/" + scopes[key] + "/" : base + key + "/";
  const result: Entry[] = [];
  for (let n = page || 1; ; n++) {
    const data = await apiFetch<Entry[] | { results: Entry[]; next: string | null; count: number }>(
      path +
        "?page_size=" +
        (page ? 12 : 200) +
        "&page=" +
        n +
        (target ? "&user=" + encodeURIComponent(target) : ""),
      { signal },
    );
    if (Array.isArray(data)) return { items: data, count: data.length };
    result.push(...data.results);
    if (!data.next || page) return { items: result, count: data.count };
  }
}
export function label(r?: Entry) {
  return r
    ? String(r.username || [r.code, r.name].filter(Boolean).join(" · ") || r.id)
    : "Unavailable";
}
export function date(value: unknown) {
  return value
    ? new Date(String(value)).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })
    : "None";
}
export const actions = ["view", "add", "edit", "delete", "approve"];
export const columns: Record<string, string[]> = {
  roles: ["name", "code", "description", "type", "status"],
  users: ["username", "full_name", "status", "session"],
  "user-roles": ["user", "role", "scope", "default", "valid_from", "expires_at", "status"],
  modules: ["name", "module_code", "icon", "order", "status"],
  menus: ["name", "module", "menu_code", "icon", "order", "status"],
  "sub-menus": ["name", "module", "parent", "menu_code", "order", "status"],
  sessions: ["username", "role_name", "login_at", "last_switched_at", "expires_at"],
  audit: ["created_at", "actor", "action", "entity_type", "entity_id", "target_user_id"],
  "role-hierarchy": ["role", "scope", "assignments", "defaults"],
};
