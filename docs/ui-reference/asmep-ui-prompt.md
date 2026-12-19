# Prompt: Build the ASMEP HRMS portal UI (exact match)

## 1. Goal

Build the ASMEP HRMS employee portal shell so that it looks and behaves **exactly** like the reference code at the end of this file.

- The reference code is the **single source of truth**.
- Match fonts, colors, spacing, sizes, menu order, icons and behavior one to one.
- Do not redesign, restyle or "improve" anything.

## 2. Stack

- If this project already uses a framework (React, Next.js, Vue, Angular), port the same markup, CSS and logic into components. Keep the **same class names and CSS variables**.
- If there is no framework, use plain files: `index.html`, `styles.css`, `app.js`.
- Keep the `MODULES` data in one separate config file (for example `modules.config.js`) so it is easy to edit.
- No extra UI libraries. No CSS frameworks. No localStorage needed.
- Every file, comment, variable name and commit message must be in English.

## 3. Brand rules (from ASMEP Brand Guidelines)

Use **only** these colors and fonts.

| Token | Value | Use |
|---|---|---|
| `--navy` | `#010073` | Header, headings, text, buttons, sidebar header, module circles |
| `--green` | `#0dc74b` | Active item, today cell, selected ring, focus ring |
| White | `#ffffff` | Page and card background |
| `--grad` | `linear-gradient(90deg, #0077b6, #00e02b)` | 3px bar under header, avatar |

| Font | Role |
|---|---|
| **Squada One** | Logo wordmark, all headings (h1, h2) |
| **Montserrat** (400, 500, 600, 700) | Body, menu, buttons, calendar, form fields |

- Load both from Google Fonts with `display=swap`.
- Do **not** use Acherus Militant. It is only for asmep.ai.
- Do **not** add any other color, font, gradient or shadow style.
- Neutral tones are only tints of navy:
  - `--tint: rgba(1,0,115,.05)`
  - `--line: rgba(1,0,115,.15)`
  - `--muted: rgba(1,0,115,.65)`
  - `--today: rgba(13,199,75,.18)`
- Dark mode (via `prefers-color-scheme` and `data-theme="dark"`):
  - `--bg: #00003a`, `--surface: #010073`, `--text: #fff`
  - `--muted: rgba(255,255,255,.7)`, `--line: rgba(255,255,255,.2)`, `--tint: rgba(255,255,255,.07)`
  - `--today: rgba(13,199,75,.28)`, `--circle: rgba(255,255,255,.12)`

## 4. Layout

| Area | Spec |
|---|---|
| Header | Sticky, navy, min height 64px, white text |
| Logo | Text wordmark `asmep` in Squada One 34px, with `Trusted Partner` below (9px, letter spacing .28em, 2px green top border) |
| Header tabs | **Dashboard only** |
| Module switcher | Right side button. Shows the **selected module icon** inside a 44px white circle, navy icon, 2px green ring. Opens a popup with one circle per module (HRMS, PMG, Procurement, Engineering, Global) |
| User block | Employee name and 36px gradient avatar with initials |
| Gradient bar | 3px, directly under header |
| Sidebar | 250px wide, header button `<Module> Menu` (navy, white text, example `PMG Menu`), then accordion menu |
| Main | Padding 24px, gap 22px, content: page title block, **Assign To** card (it also holds the demo **Preview as Role** select), **Calendar** card |
| Page title | Small breadcrumb (12px, muted) and h1 (Squada One 38px) |
| Calendar | 7 columns, 42 cells, weekday header (SUN to SAT), today cell has green tint and 2px green inset ring |

There is **no** Modules card in the main section. Modules appear only as circles in the switcher popup.

## 5. Modules, menus and sub menus

There are 3 levels. All of them come from one config list named `MODULES`.

| Level | Where it shows | Example |
|---|---|---|
| Module | Circle in the switcher popup, icon in the header | HRMS, PMG, Procurement, Engineering, Global |
| Menu (parent) | Sidebar accordion | Core Master Setup |
| Sub menu (child) | Under the parent in the sidebar | Departments |

The first menu of the selected module is open by default. Sample data for PMG, Procurement, Engineering and Global is in the reference code. Replace it with real menus later.

### How to add a new module

Add one object to `MODULES`. Nothing else needs to change.

```js
{
  name: 'Quality',
  icon: 'shield',
  menus: [
    ['Inspections', 'clip', ['Inspection Plan', 'Site Inspection']],
    ['Reports', 'chart', ['NCR Report', 'Audit Report']]
  ]
}
```

- Menu format: `[label, icon, [sub menu labels]]`.
- Icon names must match a symbol id in the SVG sprite. If a new icon is needed, add one symbol (stroke 1.8, round caps).

### Global module (RBAC and permissions)

- `Global` is an admin module with these menus: Role Management (RBAC), User Management, Module & Menu Setup, Permission Management.
- Module & Menu Setup holds the master list of modules, menus and sub menus.
- Permission Management decides which role can see which module, menu and sub menu, and which actions are allowed (view, add, edit, delete).
- In the real app, the backend returns only the allowed modules, menus and sub menus for the logged in user, in the same `MODULES` shape. The UI code does not change.
- The UI only hides items. Enforce the same permissions on the server.
- The reference code has a demo `PERMS` list and a **Preview as Role** select. It filters `MODULES` by role into a `VIEW` list, and the popup, sidebar and header icon all read from `VIEW`.
- `allow` format: `'*'` for everything, or `{ Module: '*' | { Menu: '*' | [sub menus] } }`.
- Each role also has `actions` (View, Add, Edit, Delete, Approve), shown under the page title.
- The role select is **demo only**. In production, remove it and build `VIEW` from the logged in user permissions returned by the backend.

### Engineering disciplines

- Disciplines such as Architecture, Electrical, Plumbing and Structural are **menus** inside the Engineering module.
- Their work items (Drawing Register, BOQ, Inspections, Technical Queries) are the sub menus.
- To add a new discipline (for example HVAC), add one more menu to the Engineering module.
- If a discipline needs one more level of depth, ask before changing the 3 level structure.

### HRMS menus

| Parent | Icon | Children |
|---|---|---|
| Core Master Setup | database | Departments, Designations, Grades, Branches, Project Sites, Shifts, Geo-fencing, KRA, KPI |
| Employee Management | user | Employee Master |
| Recruitment & Onboarding | user plus | Candidates, CTC Calculation, Offers, Joining Forms, Document Verification |
| Attendance & Shift Management | clock | Mobile Punch, Late Coming, Regularization |
| Leave Management | calendar | Leave Balance, Applications, Approvals, EL Deductions, LOP |
| Payroll & Compensation | wallet | CTC, Monthly Salary, Statutory Deductions, Payslips, Salary Revisions |
| Performance Management | target | Employee Ratings, Appraisal, Increments |
| HR Policies & Compliance | shield | Policy Versions, Acknowledgements, Statutory Forms, Confidential POSH Workflow |
| Employee Engagement | users | Events, Annual Budgets, Expenses, Engagement Calendar |
| Exit Management | exit | Resignation, Notice Period, Handover, Clearance, Final Settlement |
| Reports & Analytics | chart | Headcount, Attendance, Payroll, Attrition, Management Reports |

All master setup items live under **Core Master Setup**. Employee Master lives under **Employee Management**.

## 6. Behavior

- Sidebar is an accordion. Only one parent is open at a time. Clicking an open parent closes it.
- Clicking a child marks it active (green left border, bold) and updates the page title and breadcrumb.
- Selecting a module in the popup replaces the whole sidebar menu with that module menus. The sidebar header, breadcrumb and header icon update, and the page title resets to `Dashboard`.
- The switcher button opens a popup with one circle per module (60px, 4 columns, 3 columns on mobile). The label is the module name.
- The selected circle in the popup is white with a navy icon, a green ring and a bold label.
- Clicking a circle loads that module and closes the popup.
- Clicking outside the popup closes it.
- Calendar buttons: previous, next, Today. Default month is the current month.
- Circle hover lifts 3px and shows a green ring. Respect `prefers-reduced-motion`.
- Focus ring on all controls: 3px green, 2px offset.

## 7. Responsive

- Breakpoint at 760px.
- Sidebar goes above the content with a max height of 60vh and scrolls inside.
- Header hides tab labels and the user name.
- Calendar cells shrink (min height 54px).
- Popup uses 3 columns and spans the screen width with 8px side margins.
- Include safe-area insets and `viewport-fit=cover`.

## 8. Rules

- No emojis in the UI. No em-dashes in any text or code.
- Keep icons as inline SVG (stroke 1.8, round caps), same shapes as the reference.
- Do not add pages, routes, API calls or new features.
- Do not rename menu labels.
- Keep every SVG symbol id unique and different from any element id (for example the calendar grid uses `id="cal"`, so the calendar icon symbol is `calendar`).
- After building, compare with the reference side by side and fix any difference in spacing, font, color or behavior.

## 9. Done checklist

- [ ] Fonts are Squada One and Montserrat only
- [ ] Colors are navy, green, white and the gradient only
- [ ] Header has Dashboard tab only
- [ ] HRMS has 11 menus with the exact sub menus
- [ ] Core Master Setup holds all master setups
- [ ] Employee Master is under Employee Management
- [ ] Switcher button shows the selected module icon
- [ ] A new module can be added only by editing `MODULES`
- [ ] Global module exists with RBAC, module and menu permission menus
- [ ] Engineering has Architecture, Electrical, Plumbing and Structural menus
- [ ] Preview as Role hides modules, menus and sub menus by permission (demo only)
- [ ] Popup circles show the selected state
- [ ] Calendar works and highlights today
- [ ] Dark mode and mobile layout match the reference

## 10. Reference code (source of truth)

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>ASMEP HRMS Preview</title>
<meta name="claude:search" content="Sample multi-module portal shell for ASMEP. A module switcher popup with round icons (HRMS, PMG, Procurement, Engineering, Global) changes the left menu, which has parent menus and sub menus. It also has an assign-to selector, a preview-as-role selector that hides modules and menus by permission, and a monthly calendar. Styled with the ASMEP brand navy, green and white, Squada One headings and Montserrat body text.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&family=Squada+One&display=swap">
<style>
:root{--navy:#010073;--green:#0dc74b;--grad:linear-gradient(90deg,#0077b6,#00e02b);--bg:#fff;--surface:#fff;--text:#010073;--muted:rgba(1,0,115,.65);--line:rgba(1,0,115,.15);--tint:rgba(1,0,115,.05);--today:rgba(13,199,75,.18);--circle:#010073;color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#00003a;--surface:#010073;--text:#fff;--muted:rgba(255,255,255,.7);--line:rgba(255,255,255,.2);--tint:rgba(255,255,255,.07);--today:rgba(13,199,75,.28);--circle:rgba(255,255,255,.12);color-scheme:dark}}
:root[data-theme="dark"]{--bg:#00003a;--surface:#010073;--text:#fff;--muted:rgba(255,255,255,.7);--line:rgba(255,255,255,.2);--tint:rgba(255,255,255,.07);--today:rgba(13,199,75,.28);--circle:rgba(255,255,255,.12);color-scheme:dark}
*,*::before,*::after{box-sizing:inherit}
html{scroll-padding-top:env(safe-area-inset-top,0px)}
body{margin:0;background:var(--bg);color:var(--text);font:400 14px/1.5 Montserrat,"Segoe UI",Arial,sans-serif}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);background:#010073;z-index:10}
h1,h2,.wm{font-family:"Squada One",Impact,"Arial Narrow",sans-serif;font-weight:400;letter-spacing:.02em}
[hidden]{display:none!important}
button{font-family:inherit}
:focus-visible{outline:3px solid var(--green);outline-offset:2px}
svg.i{width:1em;height:1em}

.top{position:sticky;top:env(safe-area-inset-top,0px);z-index:20;display:flex;align-items:stretch;background:#010073;color:#fff;min-height:64px}
.brand{display:flex;flex-direction:column;justify-content:center;padding:0 22px;border-right:1px solid rgba(255,255,255,.2)}
.wm{font-size:34px;line-height:1}
.brand small{font-size:9px;letter-spacing:.28em;text-transform:uppercase;border-top:2px solid var(--green);padding-top:2px}
.tabs{display:flex}
.tab{background:none;border:0;border-right:1px solid rgba(255,255,255,.2);color:#fff;font:500 12px Montserrat,sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;padding:0 22px;cursor:pointer}
.tab svg{width:22px;height:22px}
.tab:hover,.tab.on{background:rgba(255,255,255,.1)}
.tab.on{box-shadow:inset 0 -3px var(--green)}
.sp{flex:1}
.appbtn{background:none;border:0;border-left:1px solid rgba(255,255,255,.2);color:#fff;padding:0 20px;cursor:pointer}
.appbtn svg{width:26px;height:26px}
.appbtn:hover,.appbtn[aria-expanded="true"]{background:rgba(255,255,255,.1)}
.who{display:flex;align-items:center;gap:10px;padding:0 18px;border-left:1px solid rgba(255,255,255,.2);font-size:12px;font-weight:600}
.av{width:36px;height:36px;border-radius:50%;background:var(--grad);display:grid;place-items:center;font-weight:700;font-size:12px}
.pop{position:absolute;right:16px;top:calc(100% + 6px);background:var(--surface);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:18px 20px;display:flex;gap:22px;box-shadow:0 10px 30px rgba(1,0,115,.3)}
.bar{height:3px;background:var(--grad)}

.shell{display:grid;grid-template-columns:250px 1fr}
aside{border-right:1px solid var(--line);background:var(--surface)}
.grp{width:100%;display:flex;justify-content:space-between;align-items:center;background:#010073;color:#fff;border:0;border-bottom:1px solid var(--line);padding:16px 18px;font:600 15px Montserrat,sans-serif;cursor:pointer;text-align:left}
aside ul{list-style:none;margin:0;padding:0}
aside li a{display:flex;align-items:center;gap:10px;padding:13px 18px;border-bottom:1px solid var(--line);border-left:4px solid transparent;color:var(--text);text-decoration:none;font-size:13px;font-weight:500}
aside li a:hover{background:var(--tint)}
aside li a.on{background:var(--tint);border-left-color:var(--green);font-weight:700}
aside li svg{width:16px;height:16px;flex:none}
aside li .sp{flex:1}

main{padding:24px;display:grid;gap:22px;align-content:start;min-width:0}
.card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:20px}
h2{font-size:28px;margin:0 0 16px;line-height:1.1}
.mods{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:22px 12px}
.mod{display:flex;flex-direction:column;align-items:center;gap:12px;background:none;border:0;color:var(--text);font:600 12px Montserrat,sans-serif;cursor:pointer;text-align:center}
.c{width:72px;height:72px;border-radius:50%;background:var(--circle);color:#fff;display:grid;place-items:center;box-shadow:0 0 0 3px var(--surface),0 0 0 5px var(--line);transition:transform .15s,box-shadow .15s}
.c svg{width:32px;height:32px}
.mod:hover .c,.mod:focus-visible .c{transform:translateY(-3px);box-shadow:0 0 0 3px var(--surface),0 0 0 5px var(--green)}
.pop .c{width:60px;height:60px}
.pop .c svg{width:28px;height:28px}
.pop .mod{font-size:11px}

.assign{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.assign label{font-weight:700}
select{font:500 13px Montserrat,sans-serif;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:10px 12px;min-width:220px}

.ch{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.ch h2{margin:0}
.btns{display:flex}
.btns button{font:600 12px Montserrat,sans-serif;background:var(--surface);color:var(--text);border:1px solid var(--line);margin-left:-1px;padding:8px 14px;cursor:pointer}
.btns button:hover{background:var(--tint)}
.btns button.on{background:var(--green);color:var(--navy);border-color:var(--green)}
.cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));border:1px solid var(--line);border-radius:8px;overflow:hidden}
.dow{background:var(--tint);text-align:center;font-weight:700;font-size:12px;padding:14px 4px;border-bottom:1px solid var(--line);border-right:1px solid var(--line)}
.day{min-height:78px;padding:8px 10px;font-weight:700;font-size:13px;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}
.dow:nth-child(7n),.day:nth-child(7n){border-right:0}
.day.out{color:var(--muted);opacity:.55;font-weight:500}
.day.today{background:var(--today);box-shadow:inset 0 0 0 2px var(--green)}

@media (max-width:760px){
.shell{grid-template-columns:1fr}
aside{border-right:0;border-bottom:1px solid var(--line)}
aside{max-height:60vh;overflow-y:auto}
.brand{padding:0 12px}.wm{font-size:28px}
.tab span,.who span{display:none}
.tab{padding:0 14px}.appbtn{padding:0 14px}.who{padding:0 10px}
main{padding:14px}.card{padding:14px}
.day{min-height:54px;padding:6px;font-size:12px}
.dow{font-size:10px;padding:10px 2px}
.pop{right:8px;gap:14px;padding:14px}
}
.pop{display:grid;grid-template-columns:repeat(5,minmax(84px,92px));gap:20px 8px}
.pop .mod{line-height:1.3}
.pt p{margin:0;font-size:12px;font-weight:500;color:var(--muted)}
.pt h1{font-size:38px;margin:2px 0 0;line-height:1.1}
aside .pm{width:100%;display:flex;align-items:center;gap:10px;background:none;border:0;border-bottom:1px solid var(--line);border-left:4px solid transparent;color:var(--text);padding:13px 14px;font:600 13px Montserrat,sans-serif;text-align:left;cursor:pointer}
aside .pm:hover{background:var(--tint)}
aside .pm[aria-expanded="true"]{border-left-color:var(--green);background:var(--tint)}
aside .pm svg{width:18px;height:18px;flex:none}
aside .pm .chev{width:14px;height:14px;margin-left:auto;transition:transform .15s}
aside .pm[aria-expanded="true"] .chev{transform:rotate(180deg)}
aside .sub{background:var(--tint)}
aside .sub a{padding:10px 18px 10px 46px;font-size:12px;font-weight:500}
aside .sub a:hover{background:var(--line)}
@media (max-width:760px){.pop{grid-template-columns:repeat(3,minmax(0,1fr));left:8px;right:8px}}
.sel{width:44px;height:44px;border-radius:50%;background:#fff;color:#010073;display:grid;place-items:center;box-shadow:0 0 0 2px var(--green)}
.appbtn .sel svg{width:24px;height:24px}
.mod[aria-pressed="true"]{font-weight:700}
.mod[aria-pressed="true"] .c{background:#fff;color:#010073;box-shadow:0 0 0 3px var(--surface),0 0 0 5px var(--green)}
@media (prefers-reduced-motion:reduce){.c{transition:none}}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
<defs>
<symbol id="dash" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 15a9 9 0 0 1 18 0"/><path d="M12 15l4-5"/><circle cx="12" cy="15" r="1.5"/></symbol>
<symbol id="clock" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
<symbol id="calendar" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></symbol>
<symbol id="grid" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"/></symbol>
<symbol id="users" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.5"/><path d="M17 14c2.5 0 4 2 4 5"/></symbol>
<symbol id="plane" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l18-7-7 18-3-8z"/></symbol>
<symbol id="mail" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></symbol>
<symbol id="wallet" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18M16 15h2"/></symbol>
<symbol id="coins" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="9" r="6"/><path d="M15 6.5A6 6 0 1 1 9.5 15"/></symbol>
<symbol id="chart" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10M10 20V4M16 20v-7M2 20h20"/></symbol>
<symbol id="doc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/></symbol>
<symbol id="user" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8"/></symbol>
<symbol id="db" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/></symbol>
<symbol id="useradd" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="10" cy="8" r="4"/><path d="M3 21c0-4 3-7 7-7M18 14v6M15 17h6"/></symbol>
<symbol id="target" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/></symbol>
<symbol id="shield" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/></symbol>
<symbol id="exit" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10 4H5v16h5M14 8l4 4-4 4M18 12H9"/></symbol>
<symbol id="lock" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></symbol>
<symbol id="clip" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="4" width="12" height="17" rx="2"/><path d="M9 4h6v3H9zM9 12h6M9 16h4"/></symbol>
<symbol id="cart" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M3 4h3l2.5 11h10L21 8H7"/></symbol>
<symbol id="gear" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/></symbol>
<symbol id="down" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></symbol>
</defs>
</svg>

<header class="top">
  <div class="brand"><span class="wm">asmep</span><small>Trusted Partner</small></div>
  <nav class="tabs" aria-label="Main">
    <button class="tab on"><svg><use href="#dash"/></svg><span>Dashboard</span></button>


  </nav>
  <div class="sp"></div>
  <button class="appbtn" id="ab" aria-expanded="false" aria-controls="pop" aria-label="Open modules"><span class="sel" id="sel"><svg><use href="#db"/></svg></span></button>
  <div class="who"><span>Employee Name</span><div class="av">EN</div></div>
  <div class="pop" id="pop" hidden></div>
</header>
<div class="bar"></div>

<div class="shell">
  <aside>
    <button class="grp" id="grp" aria-expanded="true"><span id="gt">HRMS Menu</span> <svg class="i"><use href="#down"/></svg></button>
    <ul id="menu"></ul>
  </aside>

  <main>
    <div class="pt"><p id="crumb">HRMS Menu</p><h1 id="pt">Dashboard</h1><p id="acts"></p></div>
    <section class="card assign">
      <label for="as">Assign To</label>
      <select id="as"><option>SELF</option><option>MY TEAM</option></select>
      <label for="role">Preview as Role</label>
      <select id="role"></select>
    </section>

    <section class="card" aria-labelledby="ct">
      <div class="ch">
        <div class="btns">
          <button id="prev" aria-label="Previous month">&lsaquo;</button>
          <button id="next" aria-label="Next month">&rsaquo;</button>
          <button id="tod">Today</button>
        </div>
        <h2 id="ct"></h2>
        <div class="btns"><button class="on">Month</button><button>Week</button><button>Day</button><button>List</button></div>
      </div>
      <div class="cal" id="cal"></div>
    </section>
  </main>
</div>

<script>
(function(){
  var MN="JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER".split(" ");
  var DW=["SUN","MON","TUE","WED","THU","FRI","SAT"];
  var now=new Date(), y=now.getFullYear(), m=now.getMonth();
  var cal=document.getElementById("cal"), ct=document.getElementById("ct");
  function draw(){
    ct.textContent=MN[m]+" "+y;
    var first=new Date(y,m,1).getDay(), dim=new Date(y,m+1,0).getDate(), prev=new Date(y,m,0).getDate();
    var h=DW.map(function(d){return '<div class="dow">'+d+'</div>'}).join("");
    for(var i=0;i<42;i++){
      var n=i-first+1, t=n, c="day";
      if(n<1){t=prev+n;c+=" out"}
      else if(n>dim){t=n-dim;c+=" out"}
      else if(y===now.getFullYear()&&m===now.getMonth()&&n===now.getDate()){c+=" today"}
      h+='<div class="'+c+'">'+t+'</div>';
    }
    cal.innerHTML=h;
  }
  function go(d){m+=d;if(m<0){m=11;y--}if(m>11){m=0;y++}draw()}
  document.getElementById("prev").onclick=function(){go(-1)};
  document.getElementById("next").onclick=function(){go(1)};
  document.getElementById("tod").onclick=function(){y=now.getFullYear();m=now.getMonth();draw()};
  draw();

  var ab=document.getElementById("ab"), pop=document.getElementById("pop");
  ab.onclick=function(e){e.stopPropagation();pop.hidden=!pop.hidden;ab.setAttribute("aria-expanded",String(!pop.hidden))};
  document.addEventListener("click",function(e){if(!pop.contains(e.target)){pop.hidden=true;ab.setAttribute("aria-expanded","false")}});

  var grp=document.getElementById("grp"), ul=document.getElementById("menu");
  /* HOW TO ADD A MODULE
     1. Add one object to MODULES with name, icon and menus.
     2. Each menu is [label, icon, [sub menu labels]].
     3. Icon names must match a symbol id in the SVG sprite at the top of the page.
     The popup circle, sidebar and header icon are all built from this list. */
  var MODULES=[
    {name:'HRMS',icon:'users',menus:[
      ['Core Master Setup','db',['Departments','Designations','Grades','Branches','Project Sites','Shifts','Geo-fencing','KRA','KPI']],
      ['Employee Management','user',['Employee Master']],
      ['Recruitment & Onboarding','useradd',['Candidates','CTC Calculation','Offers','Joining Forms','Document Verification']],
      ['Attendance & Shift Management','clock',['Mobile Punch','Late Coming','Regularization']],
      ['Leave Management','calendar',['Leave Balance','Applications','Approvals','EL Deductions','LOP']],
      ['Payroll & Compensation','wallet',['CTC','Monthly Salary','Statutory Deductions','Payslips','Salary Revisions']],
      ['Performance Management','target',['Employee Ratings','Appraisal','Increments']],
      ['HR Policies & Compliance','shield',['Policy Versions','Acknowledgements','Statutory Forms','Confidential POSH Workflow']],
      ['Employee Engagement','users',['Events','Annual Budgets','Expenses','Engagement Calendar']],
      ['Exit Management','exit',['Resignation','Notice Period','Handover','Clearance','Final Settlement']],
      ['Reports & Analytics','chart',['Headcount','Attendance','Payroll','Attrition','Management Reports']]
    ]},
    {name:'PMG',icon:'clip',menus:[
      ['Project Setup','target',['Project Master','Work Breakdown','Budget Baseline']],
      ['Planning & Scheduling','calendar',['Schedule','Milestones','Resource Plan']],
      ['Progress Tracking','chart',['Daily Progress','Weekly Progress','Delay Analysis']],
      ['Billing & Cost','wallet',['RA Bills','Cost Control','Variation Orders']],
      ['Reports','doc',['Project Status','MIS Reports']]
    ]},
    {name:'Procurement',icon:'cart',menus:[
      ['Vendor Management','users',['Vendor Master','Vendor Registration','Vendor Evaluation']],
      ['Purchase Requisition','doc',['Create PR','PR Approval']],
      ['RFQ & Comparison','chart',['RFQ','Quotation Comparison','Negotiation']],
      ['Purchase Orders','cart',['Create PO','PO Approval','PO Amendments']],
      ['Stores & GRN','db',['GRN','Material Issue','Stock Ledger']],
      ['Procurement Reports','chart',['Spend Analysis','Pending POs']]
    ]},
    {name:'Engineering',icon:'gear',menus:[
      ['Engineering Masters','db',['Disciplines','Drawing Types','Material Specs']],
      ['Architecture','doc',['Drawing Register','BOQ','Inspections','Technical Queries']],
      ['Electrical','gear',['Drawing Register','BOQ','Inspections','Technical Queries']],
      ['Plumbing','db',['Drawing Register','BOQ','Inspections','Technical Queries']],
      ['Structural','shield',['Drawing Register','BOQ','Inspections','Technical Queries']],
      ['Engineering Reports','chart',['Drawing Status','BOQ Summary']]
    ]},
    {name:'Global',icon:'lock',menus:[
      ['Role Management (RBAC)','lock',['Roles','Role Hierarchy']],
      ['User Management','users',['Users','User Role Mapping']],
      ['Module & Menu Setup','db',['Module Master','Menu Master','Sub Menu Master']],
      ['Permission Management','shield',['Module Permission','Menu Permission','Action Permission']]
    ]}
  ];
  var cur=0;
  function esc(s){return s.replace(/&/g,'&amp;')}
  function ic(n){return '<svg><use href="#'+n+'"/></svg>'}
  var gt=document.getElementById('gt'), pt=document.getElementById('pt'), cr=document.getElementById('crumb');
  var PERMS={
    /* allow: '*' = everything, or { Module: '*' | { Menu: '*' | [sub menus] } } */
    'Super Admin':{actions:['View','Add','Edit','Delete','Approve'],allow:'*'},
    'HR Manager':{actions:['View','Add','Edit','Approve'],allow:{HRMS:'*'}},
    'Employee':{actions:['View','Add'],allow:{HRMS:{'Leave Management':['Leave Balance','Applications'],'Attendance & Shift Management':['Mobile Punch','Regularization'],'Payroll & Compensation':['Payslips']}}},
    'Site Engineer':{actions:['View','Add'],allow:{PMG:{'Progress Tracking':'*'},Engineering:{Architecture:'*',Electrical:'*',Plumbing:'*',Structural:'*'}}},
    'Procurement Officer':{actions:['View','Add','Edit'],allow:{Procurement:'*'}}
  };
  function allowed(role){
    var P=PERMS[role].allow, out=[];
    MODULES.forEach(function(M){
      var a=P==='*'?'*':P[M.name];
      if(!a){return}
      var menus=[];
      M.menus.forEach(function(m){
        var b=a==='*'?'*':a[m[0]];
        if(!b){return}
        menus.push(b==='*'?m:[m[0],m[1],m[2].filter(function(c){return b.indexOf(c)>-1})]);
      });
      if(menus.length){out.push({name:M.name,icon:M.icon,menus:menus})}
    });
    return out;
  }
  var VIEW=MODULES;
  function renderPop(){
    var ph='';
    VIEW.forEach(function(M,i){
      ph+='<button class="mod" data-i="'+i+'" title="'+esc(M.name)+'"><span class="c">'+ic(M.icon)+'</span>'+esc(M.name)+'</button>';
    });
    pop.innerHTML=ph;
  }
  function setOpen(i,open){
    ul.querySelectorAll('.pm').forEach(function(b,j){
      var o=(j===i)&&open;
      b.setAttribute('aria-expanded',String(o));
      b.nextElementSibling.hidden=!o;
    });
  }
  function renderMenu(){
    var M=VIEW[cur], mh='';
    M.menus.forEach(function(m,i){
      mh+='<li><button class="pm" aria-expanded="false" data-i="'+i+'">'+ic(m[1])+'<span>'+esc(m[0])+'</span><svg class="chev"><use href="#down"/></svg></button><ul class="sub" hidden>'+m[2].map(function(c){return '<li><a href="#" data-i="'+i+'">'+esc(c)+'</a></li>'}).join('')+'</ul></li>';
    });
    ul.innerHTML=mh;
    gt.textContent=M.name+' Menu';
    cr.textContent=M.name+' Menu';
    pt.textContent='Dashboard';
    document.getElementById('sel').innerHTML=ic(M.icon);
    ab.title=M.name;
    ab.setAttribute('aria-label','Modules, selected: '+M.name);
    pop.querySelectorAll('.mod').forEach(function(b,j){b.setAttribute('aria-pressed',String(j===cur))});
    setOpen(0,true);
  }
  ul.addEventListener('click',function(e){
    var b=e.target.closest('.pm'), a=e.target.closest('.sub a');
    if(b){setOpen(+b.dataset.i,b.getAttribute('aria-expanded')!=='true')}
    if(a){
      e.preventDefault();
      ul.querySelectorAll('.sub a').forEach(function(x){x.classList.remove('on')});
      a.classList.add('on');
      cr.textContent=VIEW[cur].menus[+a.dataset.i][0];
      pt.textContent=a.textContent;
    }
  });
  pop.addEventListener('click',function(e){
    var m=e.target.closest('.mod');
    if(!m){return}
    cur=+m.dataset.i;
    renderMenu();
    pop.hidden=true;
    ab.setAttribute('aria-expanded','false');
  });
  var rs=document.getElementById('role'), ac=document.getElementById('acts');
  function applyRole(){
    VIEW=allowed(rs.value);
    cur=0;
    renderPop();
    renderMenu();
    ac.textContent='Role: '+rs.value+'. Allowed actions: '+PERMS[rs.value].actions.join(', ')+'.';
  }
  rs.innerHTML=Object.keys(PERMS).map(function(r){return '<option>'+r+'</option>'}).join('');
  rs.onchange=applyRole;
  applyRole();
  grp.onclick=function(){ul.hidden=!ul.hidden;grp.setAttribute("aria-expanded",String(!ul.hidden))};

  document.querySelectorAll(".tab").forEach(function(b){b.onclick=function(){document.querySelectorAll(".tab").forEach(function(x){x.classList.remove("on")});b.classList.add("on")}});

})();
</script>
</body>
</html>

```
