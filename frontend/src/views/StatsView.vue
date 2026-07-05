<script setup>
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { getShowStats, getMovieStats } from '../api/client'

const { t, te } = useI18n()
const loading = ref(true)
const activeTab = ref('shows')
const showStats = ref(null)
const movieStats = ref(null)

onMounted(async () => {
  try {
    const [ss, ms] = await Promise.all([getShowStats(), getMovieStats()])
    showStats.value = ss
    movieStats.value = ms
  } finally {
    loading.value = false
  }
})

const ratingColors = {
  bad: '#e74c3c',
  ok: '#e67e22',
  good: '#f1c40f',
  great: '#2ecc71',
  wow: '#9b59b6',
}

const maxGenreCount = computed(() => {
  if (activeTab.value === 'shows' && showStats.value?.top_genres?.length) {
    return showStats.value.top_genres[0].count
  }
  if (activeTab.value === 'movies' && movieStats.value?.top_genres?.length) {
    return movieStats.value.top_genres[0].count
  }
  return 1
})

const maxEpisodeCount = computed(() => {
  if (showStats.value?.top_shows?.length) {
    return showStats.value.top_shows[0].episodes
  }
  return 1
})

const maxRatingCount = computed(() => {
  if (!movieStats.value?.rating_distribution) return 1
  return Math.max(...Object.values(movieStats.value.rating_distribution), 1)
})
</script>

<template>
  <div class="page-stats">
    <h2 class="section-title">{{ t('stats.title') }}</h2>

    <div class="upcoming-tabs">
      <button class="tab-btn" :class="{ active: activeTab === 'shows' }" @click="activeTab = 'shows'">
        {{ t('nav.shows') }}
      </button>
      <button class="tab-btn" :class="{ active: activeTab === 'movies' }" @click="activeTab = 'movies'">
        {{ t('nav.movies') }}
      </button>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>

    <template v-else>
      <!-- Shows stats -->
      <div v-if="activeTab === 'shows' && showStats" class="stats-content">
        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-value">{{ showStats.total_shows }}</div>
            <div class="stat-label">{{ t('stats.shows') }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ showStats.followed_shows }}</div>
            <div class="stat-label">{{ t('stats.followed') }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ showStats.total_episodes }}</div>
            <div class="stat-label">{{ t('stats.episodes') }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ showStats.runtime_hours }}h</div>
            <div class="stat-label">{{ t('stats.watch_time') }}</div>
          </div>
        </div>

        <!-- Status distribution -->
        <div v-if="Object.keys(showStats.status_distribution).length" class="stats-section">
          <h3 class="stats-section-title">{{ t('stats.status_title') }}</h3>
          <div class="bar-chart">
            <div v-for="(count, status) in showStats.status_distribution" :key="status" class="bar-row">
              <div class="bar-label">{{ te('statusLabels.' + status) ? t('statusLabels.' + status) : status }}</div>
              <div class="bar-track">
                <div class="bar-fill" :style="{ width: Math.max((count / showStats.followed_shows) * 100, 4) + '%' }"></div>
              </div>
              <div class="bar-value">{{ count }}</div>
            </div>
          </div>
        </div>

        <!-- Top genres -->
        <div v-if="showStats.top_genres?.length" class="stats-section">
          <h3 class="stats-section-title">{{ t('stats.top_genres') }}</h3>
          <div class="bar-chart">
            <div v-for="genre in showStats.top_genres" :key="genre.name" class="bar-row">
              <div class="bar-label">{{ genre.name }}</div>
              <div class="bar-track">
                <div class="bar-fill bar-fill-accent" :style="{ width: (genre.count / maxGenreCount) * 100 + '%' }"></div>
              </div>
              <div class="bar-value">{{ genre.count }}</div>
            </div>
          </div>
        </div>

        <!-- Top shows -->
        <div v-if="showStats.top_shows?.length" class="stats-section">
          <h3 class="stats-section-title">{{ t('stats.top_shows') }}</h3>
          <div class="bar-chart">
            <div v-for="show in showStats.top_shows" :key="show.name" class="bar-row">
              <div class="bar-label">{{ show.name }}</div>
              <div class="bar-track">
                <div class="bar-fill bar-fill-green" :style="{ width: (show.episodes / maxEpisodeCount) * 100 + '%' }"></div>
              </div>
              <div class="bar-value">{{ show.episodes }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Movies stats -->
      <div v-if="activeTab === 'movies' && movieStats" class="stats-content">
        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-value">{{ movieStats.total_movies }}</div>
            <div class="stat-label">{{ t('stats.movies') }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ movieStats.watched_movies }}</div>
            <div class="stat-label">{{ t('stats.watched') }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ movieStats.runtime_hours }}h</div>
            <div class="stat-label">{{ t('stats.watch_time') }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ movieStats.rewatched_movies }}</div>
            <div class="stat-label">{{ t('stats.rewatched') }}</div>
          </div>
        </div>

        <!-- Rating distribution -->
        <div v-if="Object.values(movieStats.rating_distribution).some(v => v > 0)" class="stats-section">
          <h3 class="stats-section-title">{{ t('stats.rating_dist') }}</h3>
          <div class="bar-chart">
            <div v-for="(count, rating) in movieStats.rating_distribution" :key="rating" class="bar-row">
              <div class="bar-label">{{ te('ratingLabels.' + rating) ? t('ratingLabels.' + rating) : rating }}</div>
              <div class="bar-track">
                <div class="bar-fill" :style="{ width: Math.max((count / maxRatingCount) * 100, 4) + '%', background: ratingColors[rating] }"></div>
              </div>
              <div class="bar-value">{{ count }}</div>
            </div>
          </div>
        </div>

        <!-- Emotion distribution -->
        <div v-if="Object.keys(movieStats.emotion_distribution).length" class="stats-section">
          <h3 class="stats-section-title">{{ t('stats.emotions') }}</h3>
          <div class="emotion-grid">
            <div v-for="(count, name) in movieStats.emotion_distribution" :key="name" class="emotion-stat">
              <span class="emotion-emoji">{{ movieStats.emotion_emoji?.[name] || '' }}</span>
              <span class="emotion-name">{{ te('emotions.' + name) ? t('emotions.' + name) : (movieStats.emotion_labels?.[name] || name) }}</span>
              <span class="emotion-count">{{ count }}</span>
            </div>
          </div>
        </div>

        <!-- Top genres -->
        <div v-if="movieStats.top_genres?.length" class="stats-section">
          <h3 class="stats-section-title">{{ t('stats.top_genres') }}</h3>
          <div class="bar-chart">
            <div v-for="genre in movieStats.top_genres" :key="genre.name" class="bar-row">
              <div class="bar-label">{{ genre.name }}</div>
              <div class="bar-track">
                <div class="bar-fill bar-fill-accent" :style="{ width: (genre.count / maxGenreCount) * 100 + '%' }"></div>
              </div>
              <div class="bar-value">{{ genre.count }}</div>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
