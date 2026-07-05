<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getShow, getSeasonEpisodes, toggleFollow, watchEpisode, unwatchEpisode, rateEpisode, addEpisodeEmotion } from '../api/client'
import CastList from '../components/detail/CastList.vue'
import ExternalRatings from '../components/detail/ExternalRatings.vue'
import CommentSection from '../components/comments/CommentSection.vue'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const show = ref(null)
const loading = ref(true)
const openSeasons = ref({})
const seasonEpisodes = ref({})
const seasonLoading = ref({})

const RATING_STARS_MAP = { wow: 5, great: 4, good: 3, ok: 2, bad: 1 }
const EMOTION_EMOJI = { shocked: '\u{1F635}', frustrated: '\u{1F624}', sad: '\u{1F62D}', reflective: '\u{1F914}', touched: '\u{1F97A}', amused: '\u{1F929}', bored: '\u{1F611}', understood: '\u{1F60C}', thrilled: '\u{1F606}', confused: '\u{1F630}', tense: '\u{1F62C}' }

function tmdbBadgeClass(v) {
  const p = Math.round((v || 0) * 10)
  return p >= 70 ? 'bg' : p >= 50 ? 'by' : 'br'
}

function starsHtml(n) {
  return '\u2605'.repeat(n) + '\u2606'.repeat(5 - n)
}

onMounted(async () => {
  try {
    show.value = await getShow(route.params.id)
  } finally {
    loading.value = false
  }
})

async function toggleSeasonOpen(seasonNum) {
  if (openSeasons.value[seasonNum]) {
    openSeasons.value[seasonNum] = false
    return
  }
  openSeasons.value[seasonNum] = true
  if (!seasonEpisodes.value[seasonNum]) {
    seasonLoading.value[seasonNum] = true
    try {
      const data = await getSeasonEpisodes(route.params.id, seasonNum)
      seasonEpisodes.value[seasonNum] = data.episodes || []
    } finally {
      seasonLoading.value[seasonNum] = false
    }
  }
}

async function onToggleFollow() {
  const result = await toggleFollow(show.value.id)
  show.value.is_followed = result.is_followed
}

async function onWatchEpisode(ep) {
  if (ep.watched) {
    await unwatchEpisode(ep.id)
    ep.watched = false
  } else {
    await watchEpisode({ episode_id: ep.id })
    ep.watched = true
  }
}

async function onRateEpisode(ep, ratingName) {
  await rateEpisode(ep.id, { rating_name: ratingName })
  ep.my_rating = ratingName
}

async function onToggleEmotion(ep, emotionName) {
  await addEpisodeEmotion(ep.id, { emotion_name: emotionName })
  const idx = (ep.my_emotions || []).findIndex(e => e.name === emotionName)
  if (idx >= 0) {
    ep.my_emotions.splice(idx, 1)
  } else {
    ep.my_emotions = ep.my_emotions || []
    ep.my_emotions.push({ name: emotionName, emoji: EMOTION_EMOJI[emotionName] || '' })
  }
}
</script>

<template>
  <div class="page-show-detail">
  <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
  <template v-else-if="show">
    <div class="detail-backdrop" :style="{ backgroundImage: show.backdrop ? `url(${show.backdrop})` : 'linear-gradient(135deg, var(--bg2), var(--bg3))' }"></div>

    <div class="detail-content">
      <div class="detail-poster">
        <img v-if="show.poster" :src="show.poster" :alt="show.name" />
        <div v-else style="padding:30px;text-align:center;color:var(--text2);font-size:2rem">&#128250;</div>
      </div>
      <div class="detail-info">
        <h1>{{ show.name_pl || show.name }}</h1>
        <div class="detail-meta">
          <span v-if="show.first_air_date">{{ show.first_air_date.substring(0, 4) }}</span>
          <span v-if="show.vote_average" class="tmdb-score" :class="tmdbBadgeClass(show.vote_average)">
            &#9733; {{ show.vote_average.toFixed(1) }}
          </span>
          <span>{{ t('showDetail.episodes_watched', { n: show.episodes_seen || 0 }) }}</span>
          <span v-if="show.status" style="color:var(--text2)">{{ show.status }}</span>
          <button class="btn btn-outline" @click="onToggleFollow">
            {{ show.is_followed ? '✓ ' + t('common.following') : t('common.follow') }}
          </button>
        </div>

        <div class="detail-genres">
          <span v-for="g in (show.genres || [])" :key="g" class="gt">{{ g }}</span>
        </div>

        <ExternalRatings v-if="show.external_ratings" :ratings="show.external_ratings" :filmweb-rating="show.filmweb_rating" :imdb-rating="show.imdb_rating" />

        <!-- Next episode to air -->
        <div v-if="show.next_episode_to_air" style="margin:10px 0;padding:10px 14px;border-radius:12px;background:rgba(124,92,252,.08);border:1px solid rgba(124,92,252,.2);font-size:.85rem;">
          <strong style="color:var(--accent)">{{ t('showDetail.next_episode') }}</strong>
          S{{ String(show.next_episode_to_air.season_number).padStart(2,'0') }}E{{ String(show.next_episode_to_air.episode_number).padStart(2,'0') }}
          {{ show.next_episode_to_air.name ? ` — ${show.next_episode_to_air.name}` : '' }}
          <span v-if="show.next_episode_to_air.air_date" style="color:var(--text2);margin-left:8px;">{{ show.next_episode_to_air.air_date }}</span>
        </div>

        <p v-if="show.overview || show.overview_pl" class="detail-overview">
          {{ show.overview_pl || show.overview }}
        </p>

        <!-- Cast -->
        <CastList v-if="show.cast && show.cast.length" :cast="show.cast" />

        <!-- Seasons -->
        <div v-if="show.seasons && show.seasons.length" class="seasons-list">
          <h3 class="section-title">{{ t('showDetail.seasons') }}</h3>
          <template v-for="s in show.seasons" :key="s.season_number">
            <div class="season-header" :class="{ open: openSeasons[s.season_number] }"
              @click="toggleSeasonOpen(s.season_number)">
              <div class="sh-left">
                <span class="arrow">&#9654;</span>
                {{ t('showDetail.season', { n: s.season_number }) }}
              </div>
              <div class="sh-right">
                <span>{{ t('showDetail.episodes_progress', { watched: s.watched_episodes || 0, total: s.total_episodes || s.episode_count || '?' }) }}</span>
              </div>
            </div>
            <div v-if="openSeasons[s.season_number]">
              <div v-if="seasonLoading[s.season_number]" class="loading" style="padding:20px">{{ t('showDetail.loading_episodes') }}</div>
              <template v-else-if="seasonEpisodes[s.season_number]">
                <div v-for="ep in seasonEpisodes[s.season_number]" :key="ep.episode_number" class="ep-item">
                  <div class="ep-still">
                    <img v-if="ep.still" :src="ep.still" loading="lazy" />
                    <span class="ep-num">E{{ ep.episode_number }}</span>
                  </div>
                  <div class="ep-info">
                    <div class="ep-title">
                      <span>{{ ep.name || t('showDetail.episode', { n: ep.episode_number }) }}</span>
                      <span v-if="ep.watched" class="watched-check">&#10003;</span>
                      <button v-if="ep.id" class="watch-btn" :class="{ watched: ep.watched }" @click.stop="onWatchEpisode(ep)">
                        {{ ep.watched ? '✓' : t('common.watched') }}
                      </button>
                    </div>
                    <div class="ep-meta">
                      <span v-if="ep.air_date">{{ ep.air_date }}</span>
                      <span v-if="ep.runtime">{{ ep.runtime }} min</span>
                      <span v-if="ep.vote_average">&#9733; {{ ep.vote_average.toFixed(1) }}</span>
                      <span v-if="ep.watched_at">{{ t('showDetail.watched_on', { date: ep.watched_at.substring(0, 10) }) }}</span>
                      <span v-if="ep.rewatch_count > 0" class="rewatch-badge">&times;{{ ep.rewatch_count + 1 }}</span>
                    </div>
                    <div v-if="ep.overview" class="ep-desc">{{ ep.overview }}</div>
                    <div class="ep-votes" v-if="ep.id">
                      <!-- Rating -->
                      <div v-if="ep.my_rating" class="my-rating">
                        <span class="stars">{{ starsHtml(RATING_STARS_MAP[ep.my_rating] || 0) }}</span>
                        {{ ep.my_rating }}
                      </div>
                      <div v-else class="rating-picker">
                        <span v-for="(name, key) in { bad: 1, ok: 2, good: 3, great: 4, wow: 5 }" :key="key"
                          class="rating-star" @click.stop="onRateEpisode(ep, key)" :title="t('ratingPick.' + key)">
                          &#9733;
                        </span>
                      </div>
                      <!-- Emotions -->
                      <span v-for="emo in (ep.my_emotions || [])" :key="emo.name"
                        class="emo-tag" :class="`emo-${emo.name}`">
                        <span class="emo-icon">{{ emo.emoji }}</span>
                      </span>
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </template>
        </div>

        <!-- Comments -->
        <CommentSection content-type="show" :content-id="show.id" />
      </div>
    </div>
  </template>
  </div>
</template>
