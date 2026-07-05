<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getNextEpisodes, getRecentlyWatched, getNotStarted, getMoviesToWatch, getMoviesUpcoming, watchEpisode } from '../api/client'

const router = useRouter()
const { t, locale } = useI18n()
const loading = ref(true)
const nextEpisodes = ref([])
const recentlyWatched = ref([])
const notStarted = ref([])
const moviesToWatch = ref([])
const moviesUpcoming = ref([])

onMounted(async () => {
  try {
    const [next, recent, notStart, mWatch, mUpcoming] = await Promise.all([
      getNextEpisodes(),
      getRecentlyWatched(),
      getNotStarted(),
      getMoviesToWatch(),
      getMoviesUpcoming(),
    ])
    nextEpisodes.value = next
    recentlyWatched.value = recent
    notStarted.value = notStart
    moviesToWatch.value = mWatch
    moviesUpcoming.value = mUpcoming
  } finally {
    loading.value = false
  }
})

async function markWatched(ep) {
  await watchEpisode({ episode_id: ep.episode_id })
  nextEpisodes.value = nextEpisodes.value.filter(e => e.episode_id !== ep.episode_id)
}

function pad(n) { return String(n).padStart(2, '0') }

function formatDate(d) {
  if (!d) return ''
  return new Date(d).toLocaleDateString(locale.value, { day: 'numeric', month: 'short' })
}

function daysAgo(d) {
  if (!d) return ''
  const diff = Math.floor((Date.now() - new Date(d).getTime()) / 86400000)
  if (diff === 0) return t('time.today')
  if (diff === 1) return t('time.yesterday')
  return t('time.days_ago', { n: diff })
}
</script>

<template>
  <div class="page-dashboard">
    <div v-if="loading" class="loading-skeleton">
      <div v-for="i in 4" :key="i" class="skel-row"><div class="skel-block shimmer"></div></div>
    </div>

    <template v-else>
      <!-- Next to watch -->
      <section v-if="nextEpisodes.length" class="dash-section">
        <div class="dash-section-header">
          <h2>{{ t('dashboard.next_to_watch') }}</h2>
          <span class="dash-count">{{ nextEpisodes.length }}</span>
        </div>
        <div class="ep-list">
          <div v-for="ep in nextEpisodes" :key="ep.episode_id" class="ep-item" @click="router.push(`/show/${ep.show_id}`)">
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
              <div v-if="ep.air_date" class="ep-date">{{ formatDate(ep.air_date) }}</div>
            </div>
            <button class="ep-check" @click.stop="markWatched(ep)" :title="t('common.mark_watched')">&#10003;</button>
          </div>
        </div>
      </section>

      <!-- Recently watched -->
      <section v-if="recentlyWatched.length" class="dash-section">
        <div class="dash-section-header">
          <h2>{{ t('dashboard.recently_watched') }}</h2>
        </div>
        <div class="ep-list">
          <div v-for="ep in recentlyWatched" :key="ep.episode_id + '-rw'" class="ep-item" @click="router.push(`/show/${ep.show_id}`)">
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
              <div class="ep-date">{{ daysAgo(ep.watched_at) }}</div>
            </div>
          </div>
        </div>
      </section>

      <!-- Not started shows -->
      <section v-if="notStarted.length" class="dash-section">
        <div class="dash-section-header">
          <h2>{{ t('dashboard.not_started') }}</h2>
          <span class="dash-count">{{ notStarted.length }}</span>
        </div>
        <div class="poster-scroll">
          <div v-for="s in notStarted" :key="s.id" class="poster-card" @click="router.push(`/show/${s.id}`)">
            <img v-if="s.poster" :src="s.poster" :alt="s.name" />
            <div v-else class="poster-empty">&#128250;</div>
            <div class="poster-label">{{ s.name_pl || s.name }}</div>
          </div>
        </div>
      </section>

      <!-- Movies to watch -->
      <section v-if="moviesToWatch.length" class="dash-section">
        <div class="dash-section-header">
          <h2>{{ t('dashboard.movies_to_watch') }}</h2>
          <span class="dash-count">{{ moviesToWatch.length }}</span>
        </div>
        <div class="poster-scroll">
          <div v-for="m in moviesToWatch" :key="m.id" class="poster-card" @click="router.push(`/movie/${m.id}`)">
            <img v-if="m.poster" :src="m.poster" :alt="m.name" />
            <div v-else class="poster-empty">&#127916;</div>
            <div class="poster-label">{{ m.name_pl || m.name }}</div>
          </div>
        </div>
      </section>

      <!-- Upcoming movies -->
      <section v-if="moviesUpcoming.length" class="dash-section">
        <div class="dash-section-header">
          <h2>{{ t('dashboard.upcoming_movies') }}</h2>
        </div>
        <div class="poster-scroll">
          <div v-for="m in moviesUpcoming" :key="m.id" class="poster-card" @click="router.push(`/movie/${m.id}`)">
            <img v-if="m.poster" :src="m.poster" :alt="m.name" />
            <div v-else class="poster-empty">&#127916;</div>
            <div class="poster-label">{{ m.name_pl || m.name }}</div>
            <div v-if="m.days_until != null" class="poster-badge">{{ t('time.in_days', { n: m.days_until }) }}</div>
          </div>
        </div>
      </section>

      <!-- Empty state -->
      <div v-if="!nextEpisodes.length && !recentlyWatched.length && !notStarted.length && !moviesToWatch.length" class="empty-state">
        <div class="icon">&#128250;</div>
        <div class="message">{{ t('dashboard.empty') }}</div>
      </div>
    </template>
  </div>
</template>
