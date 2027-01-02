# UI implementation tracker

Use [project status](PROJECT-STATUS.md) for the current checkpoint.
The [worklog](memory/WORKLOG.md) retains implementation history.

| Task | Delivered or decided | Remaining |
|---|---|---|
| UI-001A to C | Compared the shell, static menus and design references. Company and onboarding routes exist. | Verify assigned menus in a browser. |
| UI-002A/B | Reviewed permissions and added real sidebar links, selected state and unavailable items. Both HRMS report group names resolve. | Verify direct links, history and shared destinations in new tabs. |
| UI-003 | Parent and child search, automatic expansion, desktop collapse, mobile toggle, Escape and empty group handling. | Preserve sidebar styling and original route indexes. Verify keyboard and mobile behavior. |
| UI-004 | Owner rejected the proposed header and breadcrumb redesign. | Hold until new direction. |
| UI-005/B | Audited eight stylesheets, changed six, then partially rolled back at owner request. | Preserve restored header and main content styling. Keep current sidebar, menu and submenu. |
| UI-006A/B | Reviewed references, available fields and authorized actions. | Track unsupported data separately. |
| UI-006C/D/E | Module dashboards, compact Global cards, smaller matrix, readable audit labels and Role Management display in sidebar and breadcrumb. | Verify visual fit. Preserve the internal menu key. |
| UI-006F-A/B | Reviewed assignments, actions and calendar contracts. | Runtime verification pending. |
| UI-006F-C/D | Active role filtering, expirations, attendance and leave actions, company filtering and calendar integration. | See [dashboard limits](DASHBOARD-INTEGRATION.md). |
| UI-006F-E | Proposed verification and remaining integration. | Not implemented in this checkpoint. |
| UI-007/008 | Proposed shared controls and responsive accessibility review. | Await scoped approval. |

The rollback restored legacy theme behavior. Dashboard styling follows the
supplied references. Neither decision authorizes a new site-wide redesign.
Check [acceptance](TESTING-CHECKLIST.md) before marking visual work complete.
