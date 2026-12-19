# Frontend rules (see root AGENTS.md first)
Root owner controls apply first. This guide grants no permission to read, edit, run tests or delegate.
- Data fetching with TanStack Query hooks + `apiFetch` from `@platform/api-client`. No fetch calls in components.
- Reusable UI goes in `packages/ui`, not inside a feature. Forms: validate with zod schemas in `features/<m>/src/schemas`.
- Reference feature: `features/pmg`.

## Mandatory ASMEP design system
- Use only these colors everywhere: navy `#010073`, light navy tint `#33338F`, header grey `#F5F6F8`, white `#FFFFFF`, dark grey `#383838`, and footer text tint `#D9D9EA`.
- Do not add gradients, shadows with other colors, status colors, arbitrary borders, or new hex/RGB/HSL values.
- Navy `#010073` is for brand marks, headings, primary buttons, navigation, stat cards, selected states, and footer backgrounds.
- Header background is `#F5F6F8`. Page background is `#FFFFFF`. Body text is `#383838`. Borders and soft text use `#33338F`.
- White `#FFFFFF` is for text on navy and primary page surfaces. `#D9D9EA` is only for secondary footer text.
- Use one font only across the application: `Arial, sans-serif`.
- Do not load web fonts or use font families such as IBM Plex, Inter, Roboto, or system fallback families.
- Dark mode, extra accent colors, and additional typography weights or styles are not allowed.
