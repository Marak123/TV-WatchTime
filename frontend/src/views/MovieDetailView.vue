<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getMovie, watchMovie, unwatchMovie, rateMovie, addMovieEmotion } from '../api/client'
import CastList from '../components/detail/CastList.vue'
import ExternalRatings from '../components/detail/ExternalRatings.vue'
import CommentSection from '../components/comments/CommentSection.vue'

const route = useRoute()
const { t, te } = useI18n()
const movie = ref(null)
const loading = ref(true)

const RATING_STARS_MAP = { wow: 5, great: 4, good: 3, ok: 2, bad: 1 }
const EMOTION_EMOJI = { shocked: '\u{1F635}', frustrated: '\u{1F624}', sad: '\u{1F62D}', reflective: '\u{1F914}', touched: '\u{1F97A}', amused: '\u{1F929}', bored: '\u{1F611}', understood: '\u{1F60C}', thrilled: '\u{1F606}', confused: '\u{1F630}', tense: '\u{1F62C}' }
const ALL_EMOTIONS = Object.keys(EMOTION_EMOJI)

function tmdbBadgeClass(v) {
  const p = Math.round((v || 0) * 10)
  return p >= 70 ? 'bg' : p >= 50 ? 'by' : 'br'
}

function starsHtml(n) {
  return '\u2605'.repeat(n) + '\u2606'.repeat(5 - n)
}

onMounted(async () => {
  try {
    movie.value = await getMovie(route.params.id)
  } finally {
    loading.value = false
  }
})

async function onWatchToggle() {
  if (movie.value.watched_at) {
    await unwatchMovie(movie.value.id)
    movie.value.watched_at = ''
  } else {
    await watchMovie({ movie_id: movie.value.id })
    movie.value.watched_at = new Date().toISOString()
  }
}

async function onRate(ratingName) {
  await rateMovie(movie.value.id, { rating_name: ratingName })
  movie.value.rating_name = ratingName
  movie.value.rating_5 = RATING_STARS_MAP[ratingName]
}

async function onToggleEmotion(emotionName) {
  await addMovieEmotion(movie.value.id, { emotion_name: emotionName })
  const emotions = movie.value.emotions || []
  const idx = emotions.findIndex(e => (e.name || e) === emotionName)
  if (idx >= 0) {
    emotions.splice(idx, 1)
  } else {
    emotions.push({ name: emotionName, emoji: EMOTION_EMOJI[emotionName] })
  }
  movie.value.emotions = [...emotions]
}

function hasEmotion(emotionName) {
  return (movie.value.emotions || []).some(e => (e.name || e) === emotionName)
}
</script>

<template>
  <div class="page-movie-detail">
  <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
  <template v-else-if="movie">
    <div class="detail-backdrop" :style="{ backgroundImage: movie.backdrop ? `url(${movie.backdrop})` : 'linear-gradient(135deg, var(--bg2), var(--bg3))' }"></div>

    <div class="detail-content">
      <div class="detail-poster">
        <img v-if="movie.poster" :src="movie.poster" :alt="movie.name" />
        <div v-else style="padding:30px;text-align:center;color:var(--text2);font-size:2rem">&#127916;</div>
      </div>
      <div class="detail-info">
        <h1>{{ movie.name_pl || movie.name }}</h1>
        <div class="detail-meta">
          <span v-if="movie.release_date">{{ movie.release_date.substring(0, 4) }}</span>
          <span v-if="movie.runtime_min">{{ movie.runtime_min }} min</span>
          <span v-if="movie.vote_average" class="tmdb-score" :class="tmdbBadgeClass(movie.vote_average)">
            &#9733; {{ movie.vote_average.toFixed(1) }}
          </span>
          <span v-if="movie.watched_at">{{ t('movieDetail.watched_on', { date: movie.watched_at.substring(0, 10) }) }}</span>
          <span v-if="movie.rewatch_count > 0" class="rewatch-badge">&#128257; {{ t('movieDetail.rewatched', { n: movie.rewatch_count + 1 }) }}</span>
          <button class="watch-btn" :class="{ watched: movie.watched_at }" @click="onWatchToggle">
            {{ movie.watched_at ? '✓ ' + t('common.watched') : t('movieDetail.mark_watched') }}
          </button>
        </div>

        <div class="detail-genres">
          <span v-for="g in (movie.genres || [])" :key="g" class="gt">{{ g }}</span>
        </div>

        <ExternalRatings v-if="movie.external_ratings" :ratings="movie.external_ratings" :filmweb-rating="movie.filmweb_rating" :imdb-rating="movie.imdb_rating" />

        <!-- My Rating -->
        <div style="margin-bottom: 12px;">
          <strong style="color:var(--text2);font-size:.85rem">{{ t('movieDetail.my_rating') }}</strong>
          <div v-if="movie.rating_name" class="my-rating" style="margin-top:4px;">
            <span class="stars">{{ starsHtml(movie.rating_5 || 0) }}</span>
            {{ te('ratingPick.' + movie.rating_name) ? t('ratingPick.' + movie.rating_name) : movie.rating_name }}
          </div>
          <div class="rating-picker" style="margin-top:4px;">
            <span v-for="(rname, i) in ['bad', 'ok', 'good', 'great', 'wow']" :key="rname"
              class="rating-star" :class="{ filled: movie.rating_5 >= (i + 1) }"
              @click="onRate(rname)" :title="t('ratingPick.' + rname)">
              &#9733;
            </span>
          </div>
        </div>

        <!-- My Emotions -->
        <div style="margin-bottom: 14px;">
          <strong style="color:var(--text2);font-size:.85rem">{{ t('movieDetail.my_emotions') }}</strong>
          <div class="my-emotions" style="margin-top:6px;">
            <span v-for="emo in ALL_EMOTIONS" :key="emo"
              class="emo-tag" :class="[`emo-${emo}`, { active: hasEmotion(emo) }]"
              @click="onToggleEmotion(emo)">
              <span class="emo-icon">{{ EMOTION_EMOJI[emo] }}</span>
              <span class="emo-name">{{ t('emotions.' + emo) }}</span>
            </span>
          </div>
        </div>

        <p v-if="movie.overview || movie.overview_pl" class="detail-overview">
          {{ movie.overview_pl || movie.overview }}
        </p>

        <!-- Director/Actors from OMDb -->
        <div v-if="movie.director" style="margin-bottom:8px;">
          <strong style="color:var(--text2);font-size:.85rem">{{ t('movieDetail.director') }}</strong>
          <span style="margin-left:6px;">{{ movie.director }}</span>
        </div>

        <!-- Cast -->
        <CastList v-if="movie.cast && movie.cast.length" :cast="movie.cast" />

        <!-- Comments -->
        <CommentSection content-type="movie" :content-id="movie.id" />
      </div>
    </div>
  </template>
  </div>
</template>
