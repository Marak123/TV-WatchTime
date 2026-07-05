<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { getNotifications, markRead, markAllRead } from '../api/client'
import { useNotificationsStore } from '../stores/notifications'

const router = useRouter()
const { t } = useI18n()
const notifStore = useNotificationsStore()
const notifications = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const data = await getNotifications({ per_page: 50 })
    notifications.value = data.items || []
  } finally {
    loading.value = false
  }
})

async function onMarkRead(n) {
  await markRead(n.id)
  n.is_read = true
  notifStore.fetchUnreadCount()
}

async function onMarkAllRead() {
  await markAllRead()
  notifications.value.forEach(n => n.is_read = true)
  notifStore.fetchUnreadCount()
}

function goToShow(n) {
  if (n.show_id) {
    onMarkRead(n)
    router.push(`/show/${n.show_id}`)
  }
}
</script>

<template>
  <div class="page-notifications">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
    <h2 class="section-title">{{ t('notifications.title') }}</h2>
    <button v-if="notifications.length" class="btn btn-outline" @click="onMarkAllRead">
      {{ t('notifications.mark_all_read') }}
    </button>
  </div>

  <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
  <div v-else-if="!notifications.length" class="empty-state">
    <div class="icon">&#128276;</div>
    <div class="message">{{ t('notifications.empty') }}</div>
  </div>
  <div v-else>
    <div v-for="n in notifications" :key="n.id"
      style="padding:14px 16px; border-radius:10px; margin-bottom:6px; cursor:pointer; transition:all .2s;"
      :style="{
        background: n.is_read ? 'rgba(255,255,255,.02)' : 'rgba(233,69,96,.08)',
        border: n.is_read ? '1px solid rgba(255,255,255,.04)' : '1px solid rgba(233,69,96,.2)',
      }"
      @click="goToShow(n)">
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div>
          <span v-if="!n.is_read" style="display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--accent);margin-right:8px;"></span>
          <strong>{{ n.title }}</strong>
        </div>
        <span style="color:var(--text2);font-size:.75rem;">{{ n.created_at?.substring(0, 10) }}</span>
      </div>
      <div v-if="n.body" style="color:var(--text2);font-size:.85rem;margin-top:4px;">{{ n.body }}</div>
    </div>
  </div>
  </div>
</template>
