<script setup>
const props = defineProps({
  movie: { type: Object, required: true },
})

const EMOTION_EMOJI = { shocked: '\u{1F635}', frustrated: '\u{1F624}', sad: '\u{1F62D}', reflective: '\u{1F914}', touched: '\u{1F97A}', amused: '\u{1F929}', bored: '\u{1F611}', understood: '\u{1F60C}', thrilled: '\u{1F606}', confused: '\u{1F630}', tense: '\u{1F62C}' }

function tmdbBadgeClass(v) {
  const p = Math.round((v || 0) * 10)
  return p >= 70 ? 'bg' : p >= 50 ? 'by' : 'br'
}

function starsHtml(n) {
  return '\u2605'.repeat(n) + '\u2606'.repeat(5 - n)
}
</script>

<template>
  <div class="card">
    <div class="pw">
      <img v-if="movie.poster" :src="movie.poster" :alt="movie.name" loading="lazy" />
      <div v-else class="np">&#127916;</div>
      <div v-if="movie.vote_average" class="bt" :class="tmdbBadgeClass(movie.vote_average)">
        {{ Math.round((movie.vote_average || 0) * 10) }}
      </div>
      <div v-if="movie.rating_5" class="rb">{{ starsHtml(movie.rating_5) }}</div>
      <div v-if="movie.emotions && movie.emotions.length" class="em-badge">
        {{ movie.emotions.map(e => EMOTION_EMOJI[e.name || e] || '').join('') }}
      </div>
      <div v-if="movie.rewatch_count > 0" class="rw-badge">&#128257; {{ movie.rewatch_count + 1 }}x</div>
    </div>
    <div class="ci">
      <h3 :title="movie.name_pl || movie.name">{{ movie.name_pl || movie.name }}</h3>
      <div class="meta">
        {{ movie.release_date?.substring(0, 4) || movie.watched_at?.substring(0, 4) || '' }}
        <span v-if="movie.runtime_min"> &bull; {{ movie.runtime_min }} min</span>
      </div>
      <div v-if="movie.genres && movie.genres.length" class="genres">
        <span v-for="g in movie.genres.slice(0, 3)" :key="g" class="gt">{{ g }}</span>
      </div>
    </div>
  </div>
</template>
