<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getPerson } from '../api/client'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const person = ref(null)
const loading = ref(true)

onMounted(async () => {
  try {
    person.value = await getPerson(route.params.id)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page-person">
  <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
  <template v-else-if="person">
    <div class="detail-content" style="margin-top:20px;">
      <div class="detail-poster">
        <img v-if="person.profile_path" :src="`https://image.tmdb.org/t/p/w300${person.profile_path}`" :alt="person.name" />
      </div>
      <div class="detail-info">
        <h1>{{ person.name }}</h1>
        <div class="detail-meta">
          <span v-if="person.birthday">&#127874; {{ person.birthday }}</span>
          <span v-if="person.place_of_birth">&#128205; {{ person.place_of_birth }}</span>
          <span v-if="person.known_for_department">{{ person.known_for_department }}</span>
        </div>
        <p v-if="person.biography" class="detail-overview">{{ person.biography }}</p>

        <h3 v-if="person.credits && person.credits.length" class="section-title" style="margin-top:20px;">{{ t('person.filmography') }}</h3>
        <div class="card-grid" style="grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));">
          <div v-for="c in person.credits" :key="c.id"
            class="card" @click="c.media_type === 'movie' ? router.push(`/movie/${c.id}`) : null">
            <div class="pw">
              <img v-if="c.poster_path" :src="`https://image.tmdb.org/t/p/w185${c.poster_path}`" loading="lazy" />
              <div v-else class="np">&#127916;</div>
            </div>
            <div class="ci">
              <h3 :title="c.name">{{ c.name }}</h3>
              <div class="meta">
                {{ c.character ? t('person.as_character', { character: c.character }) : '' }}
                {{ c.release_date ? ` (${c.release_date.substring(0, 4)})` : '' }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </template>
  </div>
</template>
