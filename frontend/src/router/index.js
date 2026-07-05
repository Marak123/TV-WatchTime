import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'dashboard', component: () => import('../views/DashboardView.vue') },
  { path: '/shows', name: 'shows', component: () => import('../views/ShowsView.vue') },
  { path: '/show/:id', name: 'show-detail', component: () => import('../views/ShowDetailView.vue') },
  { path: '/movies', name: 'movies', component: () => import('../views/MoviesView.vue') },
  { path: '/movie/:id', name: 'movie-detail', component: () => import('../views/MovieDetailView.vue') },
  { path: '/upcoming', name: 'upcoming', component: () => import('../views/UpcomingView.vue') },
  { path: '/discover', name: 'discover', component: () => import('../views/DiscoverView.vue') },
  { path: '/stats', name: 'stats', component: () => import('../views/StatsView.vue') },
  { path: '/search', name: 'search', component: () => import('../views/SearchView.vue') },
  { path: '/person/:id', name: 'person', component: () => import('../views/PersonView.vue') },
  { path: '/notifications', name: 'notifications', component: () => import('../views/NotificationsView.vue') },
  { path: '/settings', name: 'settings', component: () => import('../views/SettingsView.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
