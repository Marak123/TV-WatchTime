<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { getConfig, updateConfig, refreshMetadata, getRefreshProgress } from '../api/client'

const { t, te, locale } = useI18n()

const config = ref({})
const loading = ref(true)
const saving = ref(false)
const refreshing = ref(false)
const message = ref('')
const progress = ref(null)
let progressInterval = null

const keys = ref({
  tmdb_api_key: '',
  thetvdb_api_key: '',
  omdb_api_key: '',
  fanart_api_key: '',
})

// Theme
const theme = ref(localStorage.getItem('tv-theme') || 'dark')
function setTheme(name) {
  theme.value = name
  localStorage.setItem('tv-theme', name)
  document.documentElement.setAttribute('data-theme', name)
}

// Language
const lang = ref(localStorage.getItem('tv-lang') || 'en')
function setLang(code) {
  lang.value = code
  locale.value = code
  localStorage.setItem('tv-lang', code)
}

onMounted(async () => {
  document.documentElement.setAttribute('data-theme', theme.value)
  try {
    config.value = await getConfig()
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  if (progressInterval) clearInterval(progressInterval)
})

async function saveKeys() {
  saving.value = true
  message.value = ''
  try {
    const data = {}
    for (const [k, v] of Object.entries(keys.value)) {
      if (v.trim()) data[k] = v.trim()
    }
    await updateConfig(data)
    config.value = await getConfig()
    message.value = t('settings.saved')
  } catch {
    message.value = t('settings.save_error')
  } finally {
    saving.value = false
  }
}

async function onRefresh() {
  refreshing.value = true
  message.value = ''
  try {
    await refreshMetadata()
    message.value = t('settings.refresh_started')
    startProgressPolling()
  } catch {
    message.value = t('settings.error')
    refreshing.value = false
  }
}

function startProgressPolling() {
  if (progressInterval) clearInterval(progressInterval)
  progressInterval = setInterval(async () => {
    try {
      const p = await getRefreshProgress()
      progress.value = p
      if (!p.running) {
        clearInterval(progressInterval)
        progressInterval = null
        refreshing.value = false
        message.value = t('settings.done_summary', { updated: p.updated, errors: p.errors })
        config.value = await getConfig()
      }
    } catch {
      // ignore
    }
  }, 2000)
}

function phaseLabel(phase) {
  return te('refreshPhase.' + phase) ? t('refreshPhase.' + phase) : phase
}
</script>

<template>
  <div class="page-settings">
  <h2 class="section-title">{{ t('settings.title') }}</h2>

  <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
  <template v-else>
    <div style="max-width:600px;">

      <!-- Language switcher -->
      <div style="margin-bottom:20px;padding:16px;background:rgba(255,255,255,.03);border-radius:12px;border:1px solid rgba(255,255,255,.05);">
        <h3 style="margin-bottom:10px;font-size:.95rem;">{{ t('settings.language') }}</h3>
        <div style="display:flex;gap:8px;">
          <button class="sort-btn" :class="{ active: lang === 'en' }" @click="setLang('en')">English</button>
          <button class="sort-btn" :class="{ active: lang === 'pl' }" @click="setLang('pl')">Polski</button>
        </div>
      </div>

      <!-- Theme switcher -->
      <div style="margin-bottom:20px;padding:16px;background:rgba(255,255,255,.03);border-radius:12px;border:1px solid rgba(255,255,255,.05);">
        <h3 style="margin-bottom:10px;font-size:.95rem;">{{ t('settings.theme') }}</h3>
        <div style="display:flex;gap:8px;">
          <button class="sort-btn" :class="{ active: theme === 'dark' }" @click="setTheme('dark')">
            {{ t('settings.theme_dark') }}
          </button>
          <button class="sort-btn" :class="{ active: theme === 'midnight' }" @click="setTheme('midnight')">
            {{ t('settings.theme_midnight') }}
          </button>
          <button class="sort-btn" :class="{ active: theme === 'light' }" @click="setTheme('light')">
            {{ t('settings.theme_light') }}
          </button>
        </div>
      </div>

      <!-- Status -->
      <div style="margin-bottom:20px;padding:16px;background:rgba(255,255,255,.03);border-radius:12px;border:1px solid rgba(255,255,255,.05);">
        <h3 style="margin-bottom:8px;font-size:.95rem;">{{ t('settings.api_status') }}</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:.85rem;">
          <span>TMDB: <strong :style="{color: config.tmdb_key ? 'var(--green)' : '#e94560'}">{{ config.tmdb_key ? t('settings.active') : t('settings.missing') }}</strong></span>
          <span>TheTVDB: <strong :style="{color: config.thetvdb_key ? 'var(--green)' : '#e94560'}">{{ config.thetvdb_key ? t('settings.active') : t('settings.missing') }}</strong></span>
          <span>OMDb: <strong :style="{color: config.omdb_key ? 'var(--green)' : '#e94560'}">{{ config.omdb_key ? t('settings.active') : t('settings.missing') }}</strong></span>
          <span>Fanart.tv: <strong :style="{color: config.fanart_key ? 'var(--green)' : '#e94560'}">{{ config.fanart_key ? t('settings.active') : t('settings.missing') }}</strong></span>
        </div>
        <div style="margin-top:8px;color:var(--text2);font-size:.8rem;">
          {{ t('settings.cache_summary', { cache: config.cached_items || 0, shows: config.total_shows || 0, movies: config.total_movies || 0 }) }}
        </div>
      </div>

      <!-- API keys form -->
      <div style="margin-bottom:16px;">
        <label class="form-label">TMDB API Key
          <a href="https://www.themoviedb.org/settings/api" target="_blank" style="font-size:.75rem;margin-left:4px;">{{ t('settings.get') }}</a>
        </label>
        <input v-model="keys.tmdb_api_key" type="text" class="form-input" placeholder="a1b2c3d4..." />
      </div>
      <div style="margin-bottom:16px;">
        <label class="form-label">TheTVDB API Key
          <a href="https://thetvdb.com/dashboard/account/apikey" target="_blank" style="font-size:.75rem;margin-left:4px;">{{ t('settings.get') }}</a>
        </label>
        <input v-model="keys.thetvdb_api_key" type="text" class="form-input" placeholder="..." />
      </div>
      <div style="margin-bottom:16px;">
        <label class="form-label">OMDb API Key
          <a href="https://www.omdbapi.com/apikey.aspx" target="_blank" style="font-size:.75rem;margin-left:4px;">{{ t('settings.get') }}</a>
        </label>
        <input v-model="keys.omdb_api_key" type="text" class="form-input" placeholder="..." />
      </div>
      <div style="margin-bottom:16px;">
        <label class="form-label">Fanart.tv API Key
          <a href="https://fanart.tv/get-an-api-key/" target="_blank" style="font-size:.75rem;margin-left:4px;">{{ t('settings.get') }}</a>
        </label>
        <input v-model="keys.fanart_api_key" type="text" class="form-input" placeholder="..." />
      </div>

      <div style="display:flex;gap:8px;align-items:center;">
        <button class="btn btn-primary" @click="saveKeys" :disabled="saving">
          {{ saving ? t('settings.saving') : t('settings.save_keys') }}
        </button>
        <button class="btn btn-secondary" @click="onRefresh" :disabled="refreshing">
          {{ refreshing ? t('settings.refreshing') : t('settings.refresh_metadata') }}
        </button>
      </div>

      <!-- Progress bar -->
      <div v-if="progress && progress.running" style="margin-top:14px;">
        <div style="font-size:.85rem;color:var(--text2);margin-bottom:6px;">
          {{ phaseLabel(progress.phase) }} {{ progress.current }}/{{ progress.total }}
          <span style="margin-left:8px;">{{ t('settings.progress_summary', { updated: progress.updated, errors: progress.errors }) }}</span>
        </div>
        <div style="height:8px;background:var(--bg3);border-radius:4px;overflow:hidden;">
          <div style="height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2));border-radius:4px;transition:width .3s;"
            :style="{ width: progress.total ? (progress.current / progress.total * 100) + '%' : '0%' }"></div>
        </div>
      </div>

      <div v-if="message" style="margin-top:10px;color:var(--green);font-size:.85rem;">{{ message }}</div>

      <div style="margin-top:24px;padding:14px;background:rgba(255,255,255,.02);border-radius:10px;color:var(--text2);font-size:.8rem;line-height:1.6;">
        <strong>{{ t('settings.help_title') }}</strong><br>
        {{ t('settings.help_tmdb') }}<br>
        {{ t('settings.help_thetvdb') }}<br>
        {{ t('settings.help_omdb') }}<br>
        {{ t('settings.help_fanart') }}<br>
        <br>
        {{ t('settings.help_scrapers') }}
      </div>
    </div>
  </template>
  </div>
</template>
