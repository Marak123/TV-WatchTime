<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getMovies } from '../api/client'
import MovieCard from '../components/cards/MovieCard.vue'

const router = useRouter()
const { t } = useI18n()
const movies = ref([])
const loading = ref(true)
const sort = ref('name')
const viewMode = ref('grid')
const searchQ = ref('')

const sortOptions = [
  { key: 'name', labelKey: 'movies.sort_name' },
  { key: 'rating', labelKey: 'movies.sort_my_rating' },
  { key: 'tmdb_rating', labelKey: 'movies.sort_tmdb_rating' },
  { key: 'date', labelKey: 'movies.sort_date_watched' },
]

async function loadMovies() {
  loading.value = true
  try {
    const data = await getMovies({ sort: sort.value, q: searchQ.value, per_page: 200 })
    movies.value = data.items || data
  } finally {
    loading.value = false
  }
}

onMounted(loadMovies)
watch([sort, searchQ], loadMovies)
</script>

<template>
  <div class="page-movies">
  <div class="controls">
    <span class="label">{{ t('common.sort') }}</span>
    <button
      v-for="opt in sortOptions" :key="opt.key"
      class="sort-btn" :class="{ active: sort === opt.key }"
      @click="sort = opt.key"
    >{{ t(opt.labelKey) }}</button>
    <div style="margin-left: 12px;">
      <input v-model="searchQ" type="text" :placeholder="t('common.filter')"
        style="padding:5px 12px;border-radius:14px;border:1px solid rgba(255,255,255,.1);background:none;color:var(--text);font-size:.8rem;width:150px;" />
    </div>
    <div class="view-toggle">
      <button class="view-btn" :class="{ active: viewMode === 'grid' }" @click="viewMode = 'grid'">&#9638;</button>
      <button class="view-btn" :class="{ active: viewMode === 'list' }" @click="viewMode = 'list'">&#9776;</button>
    </div>
  </div>

  <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
  <div v-else class="card-grid" :class="{ 'list-view': viewMode === 'list' }">
    <MovieCard
      v-for="movie in movies" :key="movie.id || movie.uuid"
      :movie="movie"
      @click="router.push(`/movie/${movie.id}`)"
    />
    <div v-if="!movies.length" class="empty-state">
      <div class="icon">&#127916;</div>
      <div class="message">{{ t('movies.empty') }}</div>
    </div>
  </div>
  </div>
</template>
