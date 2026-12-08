# Shell pattern: sidebar + top bar + content

Contents: layout, markup, CSS, responsive drawer, icons, pitfalls.

## Layout

```
+-----------+--------------------------------------------+
| Sidebar   | Top bar: menu button (mobile), page controls|
| brand     +--------------------------------------------+
| nav items | Content (max width, page padding)          |
|           |                                            |
| profile   |                                            |
+-----------+--------------------------------------------+
```

The sidebar is fixed; the content column scrolls. Page controls that crowded the old header (language switcher, global filter bar) live in the top bar or directly under it, so the sidebar stays a pure navigation surface plus brand and profile.

## Markup (adapt names, keep existing components and events)

```vue
<div class="app-shell">
  <aside class="sidebar" :class="{ open: sidebarOpen }" aria-label="Main navigation">
    <div class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true"></span>
      <div>
        <div class="brand-name">{{ t('nav.companyName') }}</div>
        <div class="brand-sub">{{ t('nav.subtitle') }}</div>
      </div>
    </div>

    <nav class="sidebar-nav">
      <!-- one router-link per existing route; keep the existing labels and :class logic -->
      <router-link v-for="item in navItems" :key="item.to" :to="item.to"
                   class="nav-item" :class="{ active: isActive(item.to) }"
                   @click="sidebarOpen = false">
        <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true" v-html="item.icon"></svg>
        <span>{{ item.label }}</span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <ProfileMenu @show-profile-details="..." @show-tasks="..." />
    </div>
  </aside>
  <div v-if="sidebarOpen" class="scrim" @click="sidebarOpen = false"></div>

  <div class="content-column">
    <header class="topbar">
      <button class="menu-button" aria-label="Open navigation" @click="sidebarOpen = true">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
      </button>
      <FilterBar />            <!-- or whatever page-level controls the app has -->
      <LanguageSwitcher />
    </header>
    <main class="main-content"><router-view /></main>
  </div>
  <!-- modals stay where they were -->
</div>
```

Build `navItems` from the router's existing routes, with labels from the same i18n keys the old nav used. If a link has a hard-coded label, use the same text and mention it in the report. Use `isActive(path)` = exact match for `/`, `startsWith` for the others, so nested URLs highlight their parent.

`v-html` on a static, developer-written SVG path string is fine here; never feed it user data.

## CSS

```css
.app-shell { display: flex; min-height: 100vh; }

.sidebar {
  position: fixed; inset: 0 auto 0 0; width: var(--sidebar-width);
  display: flex; flex-direction: column;
  background: var(--sidebar-bg); border-right: 1px solid var(--sidebar-border);
  padding: var(--space-4); z-index: 200;
}
.sidebar-brand { display: flex; align-items: center; gap: var(--space-3); padding: var(--space-2) var(--space-2) var(--space-6); color: var(--sidebar-text-active); }
.brand-mark { width: 32px; height: 32px; border-radius: var(--radius-md); background: var(--color-primary); }
.brand-name { font-weight: 700; font-size: var(--text-base); line-height: 1.2; }
.brand-sub  { font-size: var(--text-xs); color: var(--sidebar-text); }

.sidebar-nav { display: flex; flex-direction: column; gap: var(--space-1); flex: 1; overflow-y: auto; }
.nav-item {
  display: flex; align-items: center; gap: var(--space-3);
  padding: var(--space-2) var(--space-3); border-radius: var(--radius-md);
  color: var(--sidebar-text); text-decoration: none; font-weight: 500; font-size: var(--text-sm);
  transition: background var(--transition), color var(--transition);
}
.nav-item:hover  { background: var(--sidebar-item-hover); color: var(--sidebar-text-active); }
.nav-item.active { background: var(--sidebar-item-active); color: var(--sidebar-text-active); }
.nav-icon { width: 20px; height: 20px; flex: none; fill: none; stroke: currentColor; stroke-width: 1.75; stroke-linecap: round; stroke-linejoin: round; }

.sidebar-footer { border-top: 1px solid var(--sidebar-border); padding-top: var(--space-4); }

.content-column { flex: 1; min-width: 0; margin-left: var(--sidebar-width); display: flex; flex-direction: column; }
.topbar {
  position: sticky; top: 0; z-index: 100; height: var(--topbar-height);
  display: flex; align-items: center; gap: var(--space-4);
  padding: 0 var(--page-padding);
  background: var(--color-surface); border-bottom: 1px solid var(--color-border);
}
.main-content { width: 100%; max-width: var(--content-max-width); margin: 0 auto; padding: var(--space-6) var(--page-padding); }
.menu-button, .scrim { display: none; }

@media (max-width: 900px) {
  .sidebar { transform: translateX(-100%); transition: transform var(--transition); box-shadow: var(--shadow-lg); }
  .sidebar.open { transform: none; }
  .content-column { margin-left: 0; }
  .menu-button { display: inline-flex; padding: var(--space-2); background: none; border: 0; cursor: pointer; }
  .menu-button svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 2; }
  .scrim { display: block; position: fixed; inset: 0; background: rgba(15, 23, 42, 0.5); z-index: 150; }
  :root { --page-padding: var(--space-4); }
}
```

## Page-level classes to define once, reuse everywhere

`.page-header` (title `--text-2xl` / 700, subtitle `--color-text-muted`, bottom margin `--space-6`), `.card` (surface, 1px border, `--radius-lg`, `--shadow-sm`, padding `--space-5`), `.stats-grid` and `.stat-card`, data tables (header row `--color-surface-muted`, uppercase `--text-xs` labels, 44px rows, hover tint), buttons (primary, secondary, danger share height and radius), inputs and selects (same height as buttons, focus ring). If the app already defines these globally, restyle them there instead of in each view.

## Icons

Use simple 24x24 outline paths (stroke 1.75, no fill) written inline, one per route: grid for overview, box for inventory, list or clipboard for orders, wallet for finance, trend line for forecast, refresh or cart for restocking, document for reports. Do not add an icon package unless the project already has one.

## Pitfalls

- Scoped styles in views may set their own `max-width` or `margin: 0 auto`; remove those so pages fill the content column.
- Modals use `position: fixed`; keep their z-index above the sidebar (above 200).
- Sticky headers inside views must account for the top bar height (`top: var(--topbar-height)`).
- A global `*` reset or `body` style in the old `App.vue` may duplicate `tokens.css`; keep one copy.
- Do not let the sidebar shrink: `flex: none` on the icon, `min-width: 0` on the content column to stop wide tables from overflowing the page.
