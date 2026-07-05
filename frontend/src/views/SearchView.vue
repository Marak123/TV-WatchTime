<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { searchAll, addFromSearch } from '../api/client'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const query = ref(route.query.q || '')
const results = ref([])
const loading = ref(false)
const filter = ref('all')
const addingId = ref(null)

let searchTimeout = null

function sourceClass(source) {
  if (!source) return ''
  const s = source.toLowerCase()
  if (s.includes('tmdb')) return 'tmdb'
  if (s.includes('tvdb')) return 'thetvdb'
  if (s.includes('omdb') || s.includes('imdb')) return 'imdb'
  if (s.includes('filmweb')) return 'filmweb'
  if (s.includes('fdb')) return 'fdb'
  if (s.includes('biblioteka')) return 'local'
  return ''
}

async function doSearch() {
  if (!query.value || query.value.trim().length < 2) {
    results.value = []
    return
  }
  loading.value = true
  try {
    const type = filter.value === 'all' ? '' : filter.value
    const data = await searchAll({ q: query.value.trim(), type })
    results.value = data.results || []
  } finally {
    loading.value = false
  }
}

function onInput() {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(doSearch, 400)
}

function onClickResult(item) {
  // If it's a local library item, navigate directly
  if (item.local_id) {
    if (item.type === 'series') {
      router.push(`/show/${item.local_id}`)
    } else {
      router.push(`/movie/${item.local_id}`)
    }
    return
  }
  // Otherwise add to library
  onAddToLibrary(item)
}

async function onAddToLibrary(item) {
  addingId.value = `${item.source}-${item.name}`
  try {
    const result = await addFromSearch({
      type: item.type,
      name: item.name,
      tmdb_id: item.tmdb_id,
      tvdb_id: item.tvdb_id,
      imdb_id: item.imdb_id,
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

onMounted(() => {
  if (query.value) doSearch()
})

watch(() => route.query.q, (newQ) => {
  if (newQ && newQ !== query.value) {
    query.value = newQ
    doSearch()
  }
})
</script>

<template>
  <div class="page-search">
  <h2 class="section-title">{{ t('search.title') }}</h2>

  <div style="display:flex; gap:8px; margin-bottom:16px; flex-wrap:wrap; align-items:center;">
    <input
      v-model="query"
      type="text"
      class="form-input"
      style="max-width:500px;"
      :placeholder="t('search.placeholder')"
      @input="onInput"
      @keydown.enter="doSearch"
    />
    <div style="display:flex; gap:4px;">
      <button class="sort-btn" :class="{ active: filter === 'all' }" @click="filter = 'all'; doSearch()">{{ t('search.all') }}</button>
      <button class="sort-btn" :class="{ active: filter === 'movie' }" @click="filter = 'movie'; doSearch()">{{ t('search.movies') }}</button>
      <button class="sort-btn" :class="{ active: filter === 'series' }" @click="filter = 'series'; doSearch()">{{ t('search.series') }}</button>
    </div>
  </div>

  <div v-if="loading" class="loading">{{ t('search.searching') }}</div>
  <div v-else-if="results.length === 0 && query.length >= 2" class="empty-state">
    <div class="icon">&#128269;</div>
    <div class="message">{{ t('search.no_results', { q: query }) }}</div>
  </div>
  <div v-else>
    <div v-for="item in results" :key="`${item.source}-${item.name}-${item.tmdb_id || item.tvdb_id || item.imdb_id}`"
      style="display:flex; gap:14px; padding:12px; border-radius:10px; margin-bottom:8px; background:rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.05); cursor:pointer; transition:background .2s;"
      @click="onClickResult(item)">
      <!-- Poster -->
      <div style="width:60px; min-width:60px; height:90px; border-radius:6px; overflow:hidden; background:var(--bg3);">
        <img v-if="item.poster_path && item.poster_path.startsWith('http')" :src="item.poster_path" style="width:100%;height:100%;object-fit:cover;" />
        <img v-else-if="item.poster_path" :src="`https://image.tmdb.org/t/p/w92${item.poster_path}`" style="width:100%;height:100%;object-fit:cover;" />
        <div v-else style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--text2);font-size:1.5rem;">
          {{ item.type === 'series' ? '&#128250;' : '&#127916;' }}
        </div>
      </div>
      <!-- Info -->
      <div style="flex:1; min-width:0;">
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
          <span class="source-badge" :class="sourceClass(item.source)">{{ item.source }}</span>
          <span style="font-size:.72rem; color:var(--text2); text-transform:uppercase;">{{ item.type === 'series' ? t('search.type_series') : t('search.type_movie') }}</span>
        </div>
        <div style="font-size:.95rem; font-weight:600; margin-bottom:2px;">{{ item.name }}</div>
        <div style="color:var(--text2); font-size:.78rem;">
          {{ item.first_air_date?.substring(0, 4) || item.release_date?.substring(0, 4) || item.year || '' }}
          <span v-if="item.vote_average"> &bull; &#9733; {{ item.vote_average.toFixed?.(1) || item.vote_average }}</span>
          <span v-if="item.filmweb_rating"> &bull; Filmweb: {{ item.filmweb_rating }}</span>
        </div>
        <div v-if="item.overview" style="color:var(--text2); font-size:.78rem; margin-top:2px; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;">
          {{ item.overview }}
        </div>
      </div>
      <!-- Add button -->
      <div style="display:flex; align-items:center;">
        <button v-if="item.local_id" class="btn btn-primary" style="white-space:nowrap; font-size:.78rem;">
          {{ t('common.open') }}
        </button>
        <button v-else class="btn btn-success" style="white-space:nowrap; font-size:.78rem;"
          :disabled="addingId === `${item.source}-${item.name}`">
          {{ addingId === `${item.source}-${item.name}` ? '...' : t('common.add') }}
        </button>
      </div>
    </div>
  </div>
  </div>
</template>
