import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getUnreadCount } from '../api/client'

export const useNotificationsStore = defineStore('notifications', () => {
  const unreadCount = ref(0)
  let pollInterval = null

  async function fetchUnreadCount() {
    try {
      const data = await getUnreadCount()
      unreadCount.value = data.count || 0
    } catch {
      // silent
    }
  }

  function startPolling() {
    fetchUnreadCount()
    pollInterval = setInterval(fetchUnreadCount, 60000) // every 60s
  }

  function stopPolling() {
    if (pollInterval) {
      clearInterval(pollInterval)
      pollInterval = null
    }
  }

  return { unreadCount, fetchUnreadCount, startPolling, stopPolling }
})
