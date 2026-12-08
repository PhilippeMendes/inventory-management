---
name: saas-ui-redesign
description: Redesign a Vue 3 application's UI into a modern, polished SaaS-style interface with a vertical navigation sidebar on the left (replacing the top nav bar), a slim top bar, a consistent spacing/type/color system built on CSS design tokens, and harmonized pages and components. Use this skill whenever the user asks to modernize, restyle, redesign, "make it look professional / like a SaaS app / like Linear, Stripe or Notion", move the navigation to a sidebar, replace a top navbar with a side menu, clean up inconsistent spacing, or introduce a design system in a Vue 3 + Vite project, even if they never say the word "sidebar" or "redesign".
---

# SaaS UI redesign for Vue 3

Turn a Vue 3 app that has a top navigation bar and ad-hoc styling into a coherent SaaS-style interface: left sidebar, slim top bar, one set of design tokens, consistent spacing. The point is that the result looks like one designed product, not a coat of paint on the old layout. Consistency comes from the tokens, so the order of work matters: tokens first, then the shell, then the pages.

The redesign must change how the app looks, never what it does. Routes, i18n keys, emitted events, API calls and modals keep working exactly as before. Treat any behaviour change as a bug.

## Workflow

### 1. Survey before touching anything
Read these, and summarize what you found in two or three lines for the user:
- The shell component (usually `src/App.vue`): nav markup, global `<style>`, which components it mounts (filter bar, language switcher, profile menu, modals).
- `src/main.js` router: the list of routes is the list of sidebar items. Nav labels often come from an i18n helper (`t('nav.x')`); some may be hard-coded, so check each link.
- How styles are written: scoped or global, whether CSS variables already exist, and how many hard-coded colors and `px`/`rem` values appear (`grep -c "#[0-9a-f]\{6\}"` per file is enough).
- Project rules: read `CLAUDE.md` for conventions (design system colors, "no emojis", subagent rules for `.vue` files) and follow them. If the project requires delegating `.vue` work to a specific subagent, do that.

Start the dev server or at least confirm `npm run build` passes now, so that you can tell later whether a failure is yours.

### 2. Install design tokens
Copy `assets/tokens.css` into the project (`src/styles/tokens.css`) and import it once in `main.js` before the app mounts. Adjust the palette to the project's existing brand colors rather than imposing new ones: if the app already uses slate neutrals and a blue accent, keep them and only name them. Read the file's comments; the spacing scale is the part that creates consistency, so use it everywhere.

### 3. Build the shell
Read `references/shell-pattern.md` for the layout, markup and CSS. In short:
- Fixed left sidebar (about 256px): brand at the top, nav items with inline SVG icons, profile at the bottom.
- Slim top bar inside the content column: page-level controls that used to crowd the old header (language switcher, filters).
- Content area with a max width and the standard page padding.
- Below roughly 900px, the sidebar becomes an off-canvas drawer toggled by a menu button.

Keep the existing `<router-link>` targets and the active-state logic. Keep the existing child components and their events; move them, don't rewrite them. Use inline SVG icons so the redesign adds no dependency, and give every icon-only button an `aria-label`. Make the active item obvious (tinted background plus accent color) and keep a visible keyboard focus ring.

### 4. Harmonize pages and components
Go file by file through views and components. For each:
- Replace hard-coded spacing, radius, shadow, font-size and neutral colors with tokens when the value is close to a token (a `1.25rem` gap becomes `var(--space-5)`). Round to the nearest token instead of adding one-off values; that rounding is exactly what makes the layout consistent.
- Leave semantic colors alone (status green / amber / red / blue, chart series colors) unless they clash badly; they carry meaning.
- Give cards, tables, buttons, inputs and modals one look: same radius, border, shadow, header treatment, table row height and hover state. If the same pattern is styled differently in three files, pick one and apply it to all.
- Do not restructure templates or logic while restyling. If a view needs markup changes to look right, keep them minimal.

Work in small batches and run the build after each, so a failure points at a small change.

### 5. Verify
- `npm run build` passes and the console shows no new warnings.
- Every route still renders, and the sidebar highlights the right item for each (including nested or query-string URLs).
- Check at a wide desktop width, about 1280px, and at a narrow one, about 800px, where the drawer must work.
- If a browser automation tool is available, take screenshots of at least the home page, a table page and a form or modal. Otherwise open the app and tell the user exactly which pages to look at; do not claim the design looks good without having seen it.
- Grep for leftovers: remaining top-nav classes, unused CSS, hard-coded colors that should be tokens.

### 6. Report
Say what changed in the shell, which files were harmonized, which were deliberately left alone and why, and anything that you could not verify. Do not commit unless asked.

## Principles that are easy to get wrong
- **One scale, no exceptions.** Spacing comes from the 4px-based scale. A new magic number is a smell.
- **Hierarchy over decoration.** Polish comes from alignment, whitespace, and a clear type scale (page title, section title, body, caption), not from gradients or heavy shadows. Keep shadows subtle and borders light.
- **Density suits data apps.** Inventory and finance screens are table-heavy; keep row heights compact (about 44px) and numbers right-aligned and tabular.
- **Respect the project's rules.** If the project says "no emojis in UI" or fixes a palette, that beats your taste.
- **Don't fix unrelated bugs silently.** If you notice one (a malformed attribute, a hard-coded label), mention it; fix it only if it blocks the redesign.
