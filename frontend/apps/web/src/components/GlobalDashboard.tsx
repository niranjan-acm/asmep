import { Link } from "react-router-dom";
import type { Me } from "@platform/auth";
import { date } from "../app/globalData";
import { useGlobalData } from "../hooks/useDashboard";
import { Metric, Panel } from "./DashboardCards";

function readable(value: unknown) {
  return String(value || "Unknown")
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[_-]+/g, " ")
    .replace(/\b[a-z]/g, letter => letter.toUpperCase());
}

export function GlobalDashboard({me}: {me: Me}) {
  const {can,matrix,users,roles,modules,menus,rules,audit,grants,global,loading,
    groups,counts,expiring} = useGlobalData(me);
  if (!global) return <p role="status">{loading ? "Loading access…" : "Administrator assignment required."}</p>;
  const apps = modules.data?.items;
  const permissions = rules.data?.items;
  const peak = Math.max(1,...(counts?.map(r => r.count) ?? []));
  const unused = counts?.filter(r => !r.count).length;
  const unusedText = unused === 1 ? "1 role has no users" : (unused ?? 0) + " roles have no users";
  const waiting = [users,roles,modules,menus,rules,audit,grants].some(q => q.isLoading);
  const missing = waiting ? "Loading…" : "Unavailable";
  const permissionLink = matrix && <Link to="/global/module-permission">Open permission matrix</Link>;
  return <div className="db-home db-global">
    <div className="db-line">
      <div><h1>Access control center</h1>Roles, permissions, modules, menus and logins in one place</div>
      <div className="db-actions">
        {can("roles") && can("roles","add") && <Link to="/global/roles">Create role</Link>}
        {can("menu-permission") && can("action-permission") && <Link to="/global/menu-permission">Map menu</Link>}
        {can("users") && can("users","add") && <Link className="db-primary" to="/global/users">Add user</Link>}
      </div>
    </div>
    <div className="db-grid">
      <Metric title="Users" value={(users.data?.count ?? 0).toLocaleString()} detail={users.data ? "User accounts" : missing}
        badge={can("users") && <Link to="/global/users">View users</Link>}/>
      <Metric title="Roles" value={groups?.length ?? 0}
        detail={!roles.data ? missing : permissions ? permissions.length + " permission records" : "Permissions unavailable"}
        badge={unused != null && unusedText}/>
      <Metric title="Modules and menus" value={modules.data?.count ?? 0}
        detail={modules.data && menus.data ? menus.data.count + " menus configured" : missing}/>
      <Metric title="Failed logins · 24 hours" value={0} detail="Failure data unavailable"
        badge={can("users") && <Link to="/global/sessions">View sessions</Link>}/>
    </div>
    <div className="db-pair">
      <Panel title="Access at a glance" action={permissionLink}>
        {permissions && groups && apps ? <div className="db-scroll"><table aria-label="Configured view permissions by role"><thead>
          <tr><th>Module</th>{groups.map(r => <th key={r.id}>{String(r.name)}</th>)}</tr></thead>
          <tbody>{apps.map(app => <tr key={app.id}><th>{String(app.name)}</th>
            {groups.map(r => {
              const visible = permissions.filter(p => p.role === r.id && p.module === app.id && p.is_active && p.can_view);
              return <td key={r.id}>{visible.length ? <b>{visible.some(p => !p.menu) ? "Module" : "Menu"}</b> : "—"}</td>;
            })}</tr>)}</tbody></table></div> : missing}
      </Panel>
      <Panel title="Needs attention">
        {unused != null && <div className="db-item"><strong>{unusedText}</strong>
          <Link to="/global/user-roles">Review</Link></div>}
        {expiring != null && <div className="db-item"><strong>{expiring} {expiring === 1 ? "assignment expires" : "assignments expire"} within 7 days</strong>
          <Link to="/global/user-roles">View</Link></div>}
        <p>MFA and lockout data unavailable</p>
      </Panel>
      <Panel title="Roles and their users" action={can("role-hierarchy") && <Link to="/global/role-hierarchy">Role hierarchy</Link>}>
        {counts ? counts.map(({role,count}) => <div key={role.id} className="db-count">
          <span>{String(role.name)}</span><progress aria-label={String(role.name)} max={peak} value={count}/><strong>{count}</strong>
        </div>) : missing}
      </Panel>
      <Panel title="Modules and menus" action={can("module-master") && <Link to="/global/modules">Setup</Link>}>
        {apps?.map(app => <div key={app.id} className="db-item">
          <strong>{String(app.name)}</strong>
          {menus.data && <span>{menus.data.items.filter(m => m.module === app.id).length} menus</span>}
          {permissions && <b>{permissions.filter(p => p.module === app.id).length} permissions</b>}
        </div>) ?? missing}
      </Panel>
    </div>
    <Panel title="Recent activity" action={can("roles") && <Link to="/global/audit">Open audit log</Link>}>
      {audit.data?.items.slice(0,4).map(row => <div className="db-item" key={row.id}>
        <div><strong>{readable(row.action)}</strong>
          <time>{row.actor ? String(row.actor) + " · " : ""}{date(row.created_at)}</time></div>
        <b>{readable(String(row.entity_type || "").split(".").pop())}</b>
      </div>) ?? missing}
      {audit.data?.count === 0 && <p>No recent activity</p>}
    </Panel>
  </div>;
}
