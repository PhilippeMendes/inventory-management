<template>
  <div class="app-shell" :class="{ 'sidebar-collapsed': isCollapsed }">
    <aside id="main-sidebar" class="sidebar" :class="{ open: sidebarOpen }" aria-label="Main navigation">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 24 24"><path d="M21 8l-9-5-9 5v8l9 5 9-5V8z"/><path d="M3 8l9 5 9-5M12 13v8"/></svg>
        </span>
        <div class="brand-text">
          <div class="brand-name">{{ t('nav.companyName') }}</div>
          <div class="brand-sub">{{ t('nav.subtitle') }}</div>
        </div>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isActive(item.to) }"
          :aria-label="item.label"
          :data-label="item.label"
          @click="sidebarOpen = false"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true" v-html="item.icon"></svg>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <button
        class="sidebar-toggle"
        type="button"
        :aria-label="toggleLabel"
        :aria-expanded="!isCollapsed"
        aria-controls="main-sidebar"
        @click="toggleCollapsed"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>
      </button>

      <div class="sidebar-footer">
        <ProfileMenu
          :collapsed="isCollapsed"
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>
    <div v-if="sidebarOpen" class="scrim" @click="sidebarOpen = false"></div>

    <div class="content-column">
      <header class="topbar">
        <button
          class="menu-button"
          type="button"
          aria-label="Open navigation"
          aria-controls="main-sidebar"
          :aria-expanded="sidebarOpen"
          @click="sidebarOpen = true"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
        </button>
        <div class="topbar-spacer"></div>
        <LanguageSwitcher />
      </header>
      <div class="filter-strip">
        <FilterBar />
      </div>
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()
    const sidebarOpen = ref(false)

    // Collapsible sidebar. Saved choice wins; otherwise collapse below 1200px.
    // Below 901px the off-canvas drawer is always full width (collapsed state ignored).
    const STORAGE_KEY = 'sidebar-collapsed'
    const DRAWER_MAX_WIDTH = 900
    const AUTO_COLLAPSE_BELOW = 1200

    const readSaved = () => {
      try {
        const saved = window.localStorage.getItem(STORAGE_KEY)
        if (saved === 'true') return true
        if (saved === 'false') return false
      } catch (err) {
        // storage unavailable: fall back to the viewport default
      }
      return null
    }

    const viewportWidth = ref(typeof window !== 'undefined' ? window.innerWidth : AUTO_COLLAPSE_BELOW)
    const savedPreference = ref(typeof window !== 'undefined' ? readSaved() : null)

    const isDrawer = computed(() => viewportWidth.value <= DRAWER_MAX_WIDTH)
    const isCollapsed = computed(() => {
      if (isDrawer.value) return false
      if (savedPreference.value !== null) return savedPreference.value
      return viewportWidth.value < AUTO_COLLAPSE_BELOW
    })
    const toggleLabel = computed(() =>
      isCollapsed.value ? t('nav.expandSidebar') : t('nav.collapseSidebar')
    )

    const toggleCollapsed = () => {
      const next = !isCollapsed.value
      savedPreference.value = next
      try {
        window.localStorage.setItem(STORAGE_KEY, String(next))
      } catch (err) {
        // ignore: the choice still applies for this session
      }
    }

    const onResize = () => { viewportWidth.value = window.innerWidth }
    onMounted(() => window.addEventListener('resize', onResize))
    onBeforeUnmount(() => window.removeEventListener('resize', onResize))

    // Static, developer-written SVG path markup (24x24 outline icons)
    const navItems = computed(() => [
      { to: '/', label: t('nav.overview'), icon: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>' },
      { to: '/inventory', label: t('nav.inventory'), icon: '<path d="M21 8l-9-5-9 5v8l9 5 9-5V8z"/><path d="M3 8l9 5 9-5M12 13v8"/>' },
      { to: '/orders', label: t('nav.orders'), icon: '<path d="M9 4h6a1 1 0 011 1v1H8V5a1 1 0 011-1z"/><path d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h12a2 2 0 002-2V7a2 2 0 00-2-2h-2"/><path d="M8 12h8M8 16h5"/>' },
      { to: '/spending', label: t('nav.finance'), icon: '<path d="M3 7a2 2 0 012-2h13v4"/><path d="M3 7v11a2 2 0 002 2h14a1 1 0 001-1V9a1 1 0 00-1-1H5a2 2 0 01-2-1z"/><circle cx="16" cy="14" r="1"/>' },
      { to: '/demand', label: t('nav.demandForecast'), icon: '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-7"/>' },
      { to: '/restocking', label: t('nav.restocking'), icon: '<path d="M20 11a8 8 0 00-14.5-4.5L4 8"/><path d="M4 4v4h4"/><path d="M4 13a8 8 0 0014.5 4.5L20 16"/><path d="M20 20v-4h-4"/>' },
      { to: '/reports', label: t('nav.reports'), icon: '<path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8l-5-5z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>' }
    ])

    // Exact match for '/', prefix match for the rest (nested URLs highlight their parent)
    const isActive = (path) => {
      return path === '/' ? route.path === '/' : route.path.startsWith(path)
    }
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      sidebarOpen,
      isCollapsed,
      toggleLabel,
      toggleCollapsed,
      navItems,
      isActive,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

/* ---------- Shell ---------- */
.app-shell {
  display: flex;
  min-height: 100vh;
}

.app-shell {
  --sidebar-current-width: var(--sidebar-width);
}

.app-shell.sidebar-collapsed {
  --sidebar-current-width: var(--sidebar-width-collapsed);
}

.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: var(--sidebar-current-width);
  transition: width var(--transition);
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  padding: var(--space-4);
  z-index: 200;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-2) var(--space-6);
  color: var(--sidebar-text-active);
}

.brand-mark {
  width: 32px;
  height: 32px;
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-md);
  background: var(--color-primary);
}

.brand-mark svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: var(--sidebar-text-active);
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.brand-text { min-width: 0; }

.brand-name {
  font-weight: 700;
  font-size: var(--text-base);
  line-height: 1.2;
}

.brand-sub {
  font-size: var(--text-xs);
  color: var(--sidebar-text);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  flex: 1;
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  text-decoration: none;
  font-weight: 500;
  font-size: var(--text-sm);
  transition: background var(--transition), color var(--transition);
}

.nav-item:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}

.nav-item.active {
  background: var(--sidebar-item-active);
  color: var(--sidebar-text-active);
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex: none;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.sidebar-footer {
  border-top: 1px solid var(--sidebar-border);
  padding-top: var(--space-4);
}

.sidebar-toggle {
  align-self: flex-end;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-2);
  margin-bottom: var(--space-3);
  background: none;
  border: 0;
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  cursor: pointer;
  transition: background var(--transition), color var(--transition);
}

.sidebar-toggle:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}

.sidebar-toggle svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
  transition: transform var(--transition);
}

/* ---------- Collapsed (icons-only) rail ---------- */
.sidebar-collapsed .sidebar-toggle { align-self: center; }
.sidebar-collapsed .sidebar-toggle svg { transform: rotate(180deg); }

.sidebar-collapsed .sidebar-brand {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

.sidebar-collapsed .brand-text,
.sidebar-collapsed .nav-label {
  display: none;
}

/* Allow the tooltips to escape the rail */
.sidebar-collapsed .sidebar-nav { overflow: visible; }

.sidebar-collapsed .nav-item {
  position: relative;
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

.sidebar-collapsed .nav-item::after {
  content: attr(data-label);
  position: absolute;
  left: calc(100% + var(--space-4));
  top: 50%;
  transform: translateY(-50%);
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-sm);
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
  font-size: var(--text-xs);
  white-space: nowrap;
  box-shadow: var(--shadow-md);
  opacity: 0;
  pointer-events: none;
  z-index: 300;
}

.sidebar-collapsed .nav-item:hover::after,
.sidebar-collapsed .nav-item:focus-visible::after {
  opacity: 1;
}

.content-column {
  flex: 1;
  min-width: 0;
  margin-left: var(--sidebar-current-width);
  transition: margin-left var(--transition);
  display: flex;
  flex-direction: column;
}


.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  height: var(--topbar-height);
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: 0 var(--page-padding);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.topbar-spacer { flex: 1; }

/* Strip under the top bar that hosts the FilterBar (FilterBar styles itself) */
.filter-strip {
  padding: var(--space-4) var(--page-padding) 0;
  max-width: var(--content-max-width);
  width: 100%;
  margin: 0 auto;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--space-6) var(--page-padding);
}

.menu-button,
.scrim {
  display: none;
}

.menu-button {
  align-items: center;
  justify-content: center;
  padding: var(--space-2);
  background: none;
  border: 0;
  border-radius: var(--radius-md);
  color: var(--color-text);
  cursor: pointer;
}

.menu-button:hover { background: var(--color-surface-muted); }

.menu-button svg {
  width: 24px;
  height: 24px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
}

@media (max-width: 900px) {
  :root { --page-padding: var(--space-4); }

  .sidebar {
    transform: translateX(-100%);
    transition: transform var(--transition);
    box-shadow: var(--shadow-lg);
  }

  .sidebar.open { transform: none; }
  .content-column { margin-left: 0; }
  .sidebar-toggle { display: none; }
  .menu-button { display: inline-flex; }

  .scrim {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.5);
    z-index: 150;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .content-column,
  .sidebar-toggle svg {
    transition: none;
  }
}

/* ---------- Shared page-level classes ---------- */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-5);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition: border-color var(--transition), box-shadow var(--transition);
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
  font-variant-numeric: tabular-nums;
}

.stat-card.warning .stat-value { color: var(--color-warning); }
.stat-card.success .stat-value { color: var(--color-success); }
.stat-card.danger .stat-value { color: var(--color-danger); }
.stat-card.info .stat-value { color: var(--color-info); }

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-surface-muted);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  height: var(--space-10);
  padding: 0 var(--space-3);
  font-weight: 600;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  white-space: nowrap;
}

td {
  height: 44px;
  padding: 0 var(--space-3);
  border-top: 1px solid var(--color-surface-muted);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color var(--transition);
}

tbody tr:hover {
  background: var(--color-bg);
}

/* Right-aligned tabular numbers */
.num,
.text-right {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

/* Semantic badge colors are intentionally unchanged */
.badge.success { background: #d1fae5; color: #065f46; }
.badge.warning { background: #fed7aa; color: #92400e; }
.badge.danger { background: #fecaca; color: #991b1b; }
.badge.info { background: #dbeafe; color: #1e40af; }
.badge.increasing { background: #d1fae5; color: #065f46; }
.badge.decreasing { background: #fecaca; color: #991b1b; }
.badge.stable { background: #e0e7ff; color: #3730a3; }
.badge.high { background: #fecaca; color: #991b1b; }
.badge.medium { background: #fed7aa; color: #92400e; }
.badge.low { background: #dbeafe; color: #1e40af; }

.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
