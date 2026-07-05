<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getUpcomingEpisodes, getMoviesUpcoming } from '../api/client'

const router = useRouter()
const { t, locale } = useI18n()
const loading = ref(true)
const activeTab = ref('episodes')
const upcomingEpisodes = ref([])
const upcomingMovies = ref([])

onMounted(async () => {
  try {
    const [eps, movies] = await Promise.all([
      getUpcomingEpisodes(),
      getMoviesUpcoming(),
    ])
    upcomingEpisodes.value = eps
    upcomingMovies.value = movies
  } finally {
    loading.value = false
  }
})

function pad(n) { return String(n).padStart(2, '0') }

function formatDate(d) {
  if (!d) return ''
  return new Date(d).toLocaleDateString(locale.value, { day: 'numeric', month: 'short', year: 'numeric' })
}

const groupedEpisodes = computed(() => {
  const groups = {}
  for (const ep of upcomingEpisodes.value) {
    const label = ep.days_until === 0 ? t('upcoming.group_today')
      : ep.days_until === 1 ? t('upcoming.group_tomorrow')
      : ep.days_until <= 7 ? t('upcoming.group_this_week')
      : ep.days_until <= 30 ? t('upcoming.group_this_month')
      : t('upcoming.group_later')
    if (!groups[label]) groups[label] = []
    groups[label].push(ep)
  }
  return groups
})
</script>

<template>
  <div class="page-upcoming">
    <h2 class="section-title">{{ t('upcoming.title') }}</h2>

    <div class="upcoming-tabs">
      <button class="tab-btn" :class="{ active: activeTab === 'episodes' }" @click="activeTab = 'episodes'">
        {{ t('upcoming.episodes_tab') }}
        <span v-if="upcomingEpisodes.length" class="tab-count">{{ upcomingEpisodes.length }}</span>
      </button>
      <button class="tab-btn" :class="{ active: activeTab === 'movies' }" @click="activeTab = 'movies'">
        {{ t('upcoming.movies_tab') }}
        <span v-if="upcomingMovies.length" class="tab-count">{{ upcomingMovies.length }}</span>
      </button>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>

    <template v-else>
      <!-- Episodes tab -->
      <div v-if="activeTab === 'episodes'">
        <div v-if="!upcomingEpisodes.length" class="empty-state">
          <div class="icon">&#128197;</div>
          <div class="message">{{ t('upcoming.no_episodes') }}</div>
        </div>
        <template v-else>
          <div v-for="(eps, group) in groupedEpisodes" :key="group" class="upcoming-group">
            <h3 class="upcoming-group-title">{{ group }}</h3>
            <div class="ep-list">
              <div v-for="ep in eps" :key="ep.episode_id" class="ep-item ep-item-upcoming" @click="router.push(`/show/${ep.show_id}`)">
                <div class="ep-poster">
                  <img v-if="ep.show_poster" :src="ep.show_poster" :alt="ep.show_name" />
                  <div v-else class="ep-poster-empty">&#128250;</div>
                </div>
                <div class="ep-info">
                  <div class="ep-show-name">{{ ep.show_name }}</div>
                  <div class="ep-detail">
                    <strong>S{{ pad(ep.season_number) }} | O{{ pad(ep.episode_number) }}</strong>
                  </div>
                  <div class="ep-ep-name">{{ ep.episode_name }}</div>
                  <div class="ep-date">{{ formatDate(ep.air_date) }}</div>
                </div>
                <div class="upcoming-days-badge" :class="{ soon: ep.days_until <= 1 }">
                  <template v-if="ep.days_until === 0">{{ t('time.today_short') }}</template>
                  <template v-else-if="ep.days_until === 1">{{ t('time.tomorrow') }}</template>
                  <template v-else>{{ t('time.in_days', { n: ep.days_until }) }}</template>
                </div>
              </div>
            </div>
          </div>
        </template>
      </div>

      <!-- Movies tab -->
      <div v-if="activeTab === 'movies'">
        <div v-if="!upcomingMovies.length" class="empty-state">
          <div class="icon">&#127916;</div>
          <div class="message">{{ t('upcoming.no_movies') }}</div>
        </div>
        <div v-else class="poster-scroll upcoming-movies-grid">
          <div v-for="m in upcomingMovies" :key="m.id" class="poster-card" @click="router.push(`/movie/${m.id}`)">
            <img v-if="m.poster" :src="m.poster" :alt="m.name" />
            <div v-else class="poster-empty">&#127916;</div>
            <div class="poster-label">{{ m.name_pl || m.name }}</div>
            <div v-if="m.days_until != null" class="poster-badge">{{ t('time.in_days', { n: m.days_until }) }}</div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
