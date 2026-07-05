<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getTrending, getPopular, addFromSearch } from '../api/client'

const router = useRouter()
const { t } = useI18n()
const loading = ref(true)
const activeTab = ref('shows')
const trendingShows = ref([])
const trendingMovies = ref([])
const popularShows = ref([])
const popularMovies = ref([])
const addingId = ref(null)

onMounted(async () => {
  try {
    const [ts, tm, ps, pm] = await Promise.all([
      getTrending('shows'),
      getTrending('movies'),
      getPopular('shows'),
      getPopular('movies'),
    ])
    trendingShows.value = ts
    trendingMovies.value = tm
    popularShows.value = ps
    popularMovies.value = pm
  } finally {
    loading.value = false
  }
})

async function addToLibrary(item) {
  const key = `${item.tmdb_id}-${item.type}`
  addingId.value = key
  try {
    const result = await addFromSearch({
      type: item.type,
      name: item.name,
      tmdb_id: item.tmdb_id,
      poster_path: item.poster_path,
      overview: item.overview,
      vote_average: item.vote_average,
      first_air_date: item.first_air_date,
      release_date: item.release_date,
    })
    if (result.type === 'series') {
      router.push(`/show/${result.id}`)
    } else {
      router.push(`/movie/${result.id}`)
    }
  } finally {
    addingId.value = null
  }
}

function posterUrl(path) {
  return path ? `https://image.tmdb.org/t/p/w342${path}` : ''
}

function backdropUrl(path) {
  return path ? `https://image.tmdb.org/t/p/w780${path}` : ''
}

function isAdding(item) {
  return addingId.value === `${item.tmdb_id}-${item.type}`
}
</script>

<template>
  <div class="page-discover">
    <h2 class="section-title">{{ t('discover.title') }}</h2>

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
      <!-- Shows tab -->
      <div v-if="activeTab === 'shows'" class="discover-content">
        <!-- Trending hero -->
        <section v-if="trendingShows.length" class="discover-section">
          <h3 class="discover-section-title">{{ t('discover.trending') }}</h3>
          <div class="discover-hero-scroll">
            <div v-for="item in trendingShows.slice(0, 6)" :key="'th-'+item.tmdb_id"
              class="discover-hero-card"
              :style="item.backdrop_path ? { backgroundImage: `url(${backdropUrl(item.backdrop_path)})` } : {}"
            >
              <div class="discover-hero-overlay">
                <div class="discover-hero-info">
                  <div class="discover-hero-title">{{ item.name }}</div>
                  <div class="discover-hero-meta">
                    <span v-if="item.vote_average" class="discover-hero-rating">{{ item.vote_average.toFixed(1) }}</span>
                    <span v-if="item.first_air_date">{{ item.first_air_date.substring(0,4) }}</span>
                  </div>
                  <p class="discover-hero-desc">{{ item.overview }}</p>
                </div>
                <button class="btn btn-success btn-sm discover-add-btn"
                  @click.stop="addToLibrary(item)" :disabled="isAdding(item)">
                  {{ isAdding(item) ? '...' : t('common.add') }}
                </button>
              </div>
            </div>
          </div>
        </section>

        <!-- Popular shows grid -->
        <section v-if="popularShows.length" class="discover-section">
          <h3 class="discover-section-title">{{ t('discover.popular') }}</h3>
          <div class="discover-grid">
            <div v-for="item in popularShows" :key="'ps-'+item.tmdb_id" class="discover-grid-card"
              @click="addToLibrary(item)">
              <div class="discover-grid-poster">
                <img v-if="item.poster_path" :src="posterUrl(item.poster_path)" :alt="item.name" />
                <div v-else class="discover-grid-poster-empty">&#128250;</div>
                <div v-if="item.vote_average" class="discover-grid-rating">{{ item.vote_average.toFixed(1) }}</div>
                <div class="discover-grid-overlay">
                  <button class="btn btn-success btn-sm" :disabled="isAdding(item)">
                    {{ isAdding(item) ? '...' : t('common.add') }}
                  </button>
                </div>
              </div>
              <div class="discover-grid-label">{{ item.name }}</div>
              <div class="discover-grid-year" v-if="item.first_air_date">{{ item.first_air_date.substring(0,4) }}</div>
            </div>
          </div>
        </section>

        <!-- Rest of trending -->
        <section v-if="trendingShows.length > 6" class="discover-section">
          <h3 class="discover-section-title">{{ t('discover.more_trending') }}</h3>
          <div class="discover-grid">
            <div v-for="item in trendingShows.slice(6)" :key="'ts2-'+item.tmdb_id" class="discover-grid-card"
              @click="addToLibrary(item)">
              <div class="discover-grid-poster">
                <img v-if="item.poster_path" :src="posterUrl(item.poster_path)" :alt="item.name" />
                <div v-else class="discover-grid-poster-empty">&#128250;</div>
                <div v-if="item.vote_average" class="discover-grid-rating">{{ item.vote_average.toFixed(1) }}</div>
                <div class="discover-grid-overlay">
                  <button class="btn btn-success btn-sm" :disabled="isAdding(item)">
                    {{ isAdding(item) ? '...' : t('common.add') }}
                  </button>
                </div>
              </div>
              <div class="discover-grid-label">{{ item.name }}</div>
              <div class="discover-grid-year" v-if="item.first_air_date">{{ item.first_air_date.substring(0,4) }}</div>
            </div>
          </div>
        </section>
      </div>

      <!-- Movies tab -->
      <div v-if="activeTab === 'movies'" class="discover-content">
        <!-- Trending hero -->
        <section v-if="trendingMovies.length" class="discover-section">
          <h3 class="discover-section-title">{{ t('discover.trending') }}</h3>
          <div class="discover-hero-scroll">
            <div v-for="item in trendingMovies.slice(0, 6)" :key="'tmh-'+item.tmdb_id"
              class="discover-hero-card"
              :style="item.backdrop_path ? { backgroundImage: `url(${backdropUrl(item.backdrop_path)})` } : {}"
            >
              <div class="discover-hero-overlay">
                <div class="discover-hero-info">
                  <div class="discover-hero-title">{{ item.name }}</div>
                  <div class="discover-hero-meta">
                    <span v-if="item.vote_average" class="discover-hero-rating">{{ item.vote_average.toFixed(1) }}</span>
                    <span v-if="item.release_date">{{ item.release_date.substring(0,4) }}</span>
                  </div>
                  <p class="discover-hero-desc">{{ item.overview }}</p>
                </div>
                <button class="btn btn-success btn-sm discover-add-btn"
                  @click.stop="addToLibrary(item)" :disabled="isAdding(item)">
                  {{ isAdding(item) ? '...' : t('common.add') }}
                </button>
              </div>
            </div>
          </div>
        </section>

        <!-- Popular movies grid -->
        <section v-if="popularMovies.length" class="discover-section">
          <h3 class="discover-section-title">{{ t('discover.popular') }}</h3>
          <div class="discover-grid">
            <div v-for="item in popularMovies" :key="'pm-'+item.tmdb_id" class="discover-grid-card"
              @click="addToLibrary(item)">
              <div class="discover-grid-poster">
                <img v-if="item.poster_path" :src="posterUrl(item.poster_path)" :alt="item.name" />
                <div v-else class="discover-grid-poster-empty">&#127916;</div>
                <div v-if="item.vote_average" class="discover-grid-rating">{{ item.vote_average.toFixed(1) }}</div>
                <div class="discover-grid-overlay">
                  <button class="btn btn-success btn-sm" :disabled="isAdding(item)">
                    {{ isAdding(item) ? '...' : t('common.add') }}
                  </button>
                </div>
              </div>
              <div class="discover-grid-label">{{ item.name }}</div>
              <div class="discover-grid-year" v-if="item.release_date">{{ item.release_date.substring(0,4) }}</div>
            </div>
          </div>
        </section>

        <!-- Rest of trending -->
        <section v-if="trendingMovies.length > 6" class="discover-section">
          <h3 class="discover-section-title">{{ t('discover.more_trending') }}</h3>
          <div class="discover-grid">
            <div v-for="item in trendingMovies.slice(6)" :key="'tm2-'+item.tmdb_id" class="discover-grid-card"
              @click="addToLibrary(item)">
              <div class="discover-grid-poster">
                <img v-if="item.poster_path" :src="posterUrl(item.poster_path)" :alt="item.name" />
                <div v-else class="discover-grid-poster-empty">&#127916;</div>
                <div v-if="item.vote_average" class="discover-grid-rating">{{ item.vote_average.toFixed(1) }}</div>
                <div class="discover-grid-overlay">
                  <button class="btn btn-success btn-sm" :disabled="isAdding(item)">
                    {{ isAdding(item) ? '...' : t('common.add') }}
                  </button>
                </div>
              </div>
              <div class="discover-grid-label">{{ item.name }}</div>
              <div class="discover-grid-year" v-if="item.release_date">{{ item.release_date.substring(0,4) }}</div>
            </div>
          </div>
        </section>
      </div>
    </template>
  </div>
</template>
