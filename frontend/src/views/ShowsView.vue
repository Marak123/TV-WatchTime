<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getShows } from '../api/client'
import ShowCard from '../components/cards/ShowCard.vue'

const router = useRouter()
const { t } = useI18n()
const shows = ref([])
const loading = ref(true)
const sort = ref('episodes')
const viewMode = ref('grid')
const searchQ = ref('')
const total = ref(0)

const sortOptions = [
  { key: 'episodes', labelKey: 'shows.sort_episodes' },
  { key: 'name', labelKey: 'shows.sort_name' },
  { key: 'date', labelKey: 'shows.sort_date' },
  { key: 'rating', labelKey: 'shows.sort_rating' },
]

async function loadShows() {
  loading.value = true
  try {
    const data = await getShows({ sort: sort.value, q: searchQ.value, per_page: 200 })
    shows.value = data.items || data
    total.value = data.total || shows.value.length
  } finally {
    loading.value = false
  }
}

onMounted(loadShows)
watch([sort, searchQ], loadShows)
</script>

<template>
  <div class="page-shows">
  <div class="controls">
    <span class="label">{{ t('common.sort') }}</span>
    <button
      v-for="opt in sortOptions"
      :key="opt.key"
      class="sort-btn"
      :class="{ active: sort === opt.key }"
      @click="sort = opt.key"
    >{{ t(opt.labelKey) }}</button>

    <div style="margin-left: 12px;">
      <input
        v-model="searchQ"
        type="text"
        :placeholder="t('common.filter')"
        style="padding:5px 12px;border-radius:14px;border:1px solid rgba(255,255,255,.1);background:none;color:var(--text);font-size:.8rem;width:150px;"
      />
    </div>

    <div class="view-toggle">
      <button class="view-btn" :class="{ active: viewMode === 'grid' }" @click="viewMode = 'grid'">&#9638;</button>
      <button class="view-btn" :class="{ active: viewMode === 'list' }" @click="viewMode = 'list'">&#9776;</button>
    </div>
  </div>

  <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
  <div v-else class="card-grid" :class="{ 'list-view': viewMode === 'list' }">
    <ShowCard
      v-for="show in shows"
      :key="show.id || show.tvdb_id"
      :show="show"
      @click="router.push(`/show/${show.id}`)"
    />
    <div v-if="!shows.length" class="empty-state">
      <div class="icon">&#128250;</div>
      <div class="message">{{ t('shows.empty') }}</div>
    </div>
  </div>
  </div>
</template>
