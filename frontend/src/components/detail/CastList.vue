<script setup>
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'

defineProps({
  cast: { type: Array, required: true },
})

const router = useRouter()
const { t } = useI18n()

function goToPerson(member) {
  if (member.person_id || member.tmdb_person_id) {
    router.push(`/person/${member.person_id || member.tmdb_person_id}`)
  }
}
</script>

<template>
  <div style="margin-bottom: 14px;">
    <h3 class="section-title">{{ t('cast.title') }}</h3>
    <div class="cast-grid">
      <div v-for="member in cast.slice(0, 20)" :key="member.person_id || member.name"
        class="cast-card" @click="goToPerson(member)">
        <img v-if="member.profile_path"
          :src="member.profile_path.startsWith('http') ? member.profile_path : `https://image.tmdb.org/t/p/w185${member.profile_path}`"
          :alt="member.name" loading="lazy" />
        <div v-else style="width:80px;height:80px;border-radius:50%;background:var(--bg3);display:flex;align-items:center;justify-content:center;font-size:1.5rem;color:var(--text2);margin:0 auto;">
          &#128100;
        </div>
        <div class="cast-name">{{ member.name }}</div>
        <div class="cast-char">{{ member.character || member.role || '' }}</div>
      </div>
    </div>
  </div>
</template>
