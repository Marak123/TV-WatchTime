<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useNotificationsStore } from './stores/notifications'

const router = useRouter()
const route = useRoute()
const { t } = useI18n()
const notifStore = useNotificationsStore()
const searchQuery = ref('')
let searchTimeout = null

function onSearch() {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    if (searchQuery.value.trim().length >= 2) {
      router.push({ name: 'search', query: { q: searchQuery.value.trim() } })
    }
  }, 400)
}

onMounted(() => {
  notifStore.startPolling()
  // Restore theme
  const saved = localStorage.getItem('tv-theme') || 'dark'
  document.documentElement.setAttribute('data-theme', saved)
})

const sidebarItems = [
  { to: '/', labelKey: 'nav.dashboard', icon: '&#9632;', exact: true },
  { to: '/shows', labelKey: 'nav.shows', icon: '&#128250;' },
  { to: '/movies', labelKey: 'nav.movies', icon: '&#127916;' },
  { to: '/upcoming', labelKey: 'nav.upcoming', icon: '&#128197;' },
  { to: '/discover', labelKey: 'nav.discover', icon: '&#127775;' },
  { to: '/stats', labelKey: 'nav.stats', icon: '&#128200;' },
  { to: '/search', labelKey: 'nav.search', icon: '&#128269;' },
  { to: '/notifications', labelKey: 'nav.notifications', icon: '&#128276;', badge: true },
]
const mobileItems = [
  { to: '/', labelKey: 'nav.dashboard', icon: '&#9632;', exact: true },
  { to: '/upcoming', labelKey: 'nav.upcoming', icon: '&#128197;' },
  { to: '/discover', labelKey: 'nav.discover', icon: '&#127775;' },
  { to: '/search', labelKey: 'nav.search', icon: '&#128269;' },
  { to: '/stats', labelKey: 'nav.stats', icon: '&#128200;' },
]
</script>

<template>
  <div class="app-layout">
    <!-- Sidebar (desktop) -->
    <aside class="sidebar">
      <router-link to="/" class="sidebar-logo">TV WatchTime</router-link>
      <nav class="sidebar-nav">
        <router-link
          v-for="item in sidebarItems"
          :key="item.to"
          :to="item.to"
          class="sidebar-item"
          :class="{ active: item.exact ? route.path === item.to : route.path.startsWith(item.to) }"
        >
          <span class="nav-icon" v-html="item.icon"></span>
          {{ t(item.labelKey) }}
          <span v-if="item.badge && notifStore.unreadCount > 0" class="sidebar-badge">
            {{ notifStore.unreadCount }}
          </span>
        </router-link>
        <router-link to="/settings" class="sidebar-item" :class="{ active: route.path === '/settings' }">
          <span class="nav-icon">&#9881;</span>
          {{ t('nav.settings') }}
        </router-link>
      </nav>
    </aside>

    <!-- Main content -->
    <div class="main-content">
      <div class="main-header">
        <div class="search-bar">
          <div class="search-wrapper">
            <span class="search-icon">&#128269;</span>
            <input
              v-model="searchQuery"
              type="text"
              :placeholder="t('nav.search_placeholder')"
              @input="onSearch"
              @keydown.enter="onSearch"
            />
          </div>
        </div>
        <router-link to="/notifications" class="notification-bell">
          &#128276;
          <span v-if="notifStore.unreadCount > 0" class="notification-badge">
            {{ notifStore.unreadCount }}
          </span>
        </router-link>
        <router-link to="/settings" class="settings-btn">&#9881;</router-link>
      </div>

      <div class="main">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" :key="route.fullPath" />
          </transition>
        </router-view>
      </div>
    </div>

    <!-- Bottom tabs (mobile) -->
    <div class="bottom-tabs">
      <div class="bottom-tabs-inner">
        <router-link
          v-for="item in mobileItems"
          :key="'tab-' + item.to"
          :to="item.to"
          class="tab-item"
          :class="{ active: item.exact ? route.path === item.to : route.path.startsWith(item.to) }"
        >
          <span class="tab-icon" v-html="item.icon"></span>
          {{ item.label }}
        </router-link>
      </div>
    </div>
  </div>
</template>
