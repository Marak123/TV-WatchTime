<script setup>
import { useI18n } from 'vue-i18n'

const props = defineProps({
  show: { type: Object, required: true },
})

const { t } = useI18n()

function tmdbBadgeClass(v) {
  const p = Math.round((v || 0) * 10)
  return p >= 70 ? 'bg' : p >= 50 ? 'by' : 'br'
}
</script>

<template>
  <div class="card">
    <div class="pw">
      <img v-if="show.poster" :src="show.poster" :alt="show.name" loading="lazy" />
      <div v-else class="np">&#128250;</div>
      <div v-if="show.vote_average" class="bt" :class="tmdbBadgeClass(show.vote_average)">
        {{ Math.round((show.vote_average || 0) * 10) }}
      </div>
      <div v-if="show.episodes_seen" class="eb">{{ show.episodes_seen }} {{ t('common.episodes_short') }}</div>
    </div>
    <div class="ci">
      <h3 :title="show.name_pl || show.name">{{ show.name_pl || show.name }}</h3>
      <div class="meta">
        {{ show.first_air_date?.substring(0, 4) || '' }}
        <span v-if="show.status"> &bull; {{ show.status }}</span>
      </div>
      <div v-if="show.genres && show.genres.length" class="genres">
        <span v-for="g in show.genres.slice(0, 3)" :key="g" class="gt">{{ g }}</span>
      </div>
    </div>
  </div>
</template>
