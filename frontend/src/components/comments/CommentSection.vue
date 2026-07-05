<script setup>
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { getComments, createComment, updateComment, deleteComment } from '../../api/client'

const props = defineProps({
  contentType: { type: String, required: true },
  contentId: { type: [Number, String], required: true },
})

const { t } = useI18n()

const comments = ref([])
const newComment = ref('')
const loading = ref(true)
const submitting = ref(false)
const editingId = ref(null)
const editText = ref('')

onMounted(async () => {
  try {
    const data = await getComments({ content_type: props.contentType, content_id: props.contentId })
    comments.value = data.items || data || []
  } finally {
    loading.value = false
  }
})

async function onSubmit() {
  if (!newComment.value.trim()) return
  submitting.value = true
  try {
    const created = await createComment({
      content_type: props.contentType,
      content_id: props.contentId,
      body: newComment.value.trim(),
    })
    comments.value.unshift(created)
    newComment.value = ''
  } finally {
    submitting.value = false
  }
}

function startEdit(comment) {
  editingId.value = comment.id
  editText.value = comment.body
}

function cancelEdit() {
  editingId.value = null
  editText.value = ''
}

async function saveEdit(comment) {
  if (!editText.value.trim()) return
  const updated = await updateComment(comment.id, { body: editText.value.trim() })
  comment.body = updated.body || editText.value.trim()
  editingId.value = null
  editText.value = ''
}

async function onDelete(comment) {
  await deleteComment(comment.id)
  comments.value = comments.value.filter(c => c.id !== comment.id)
}
</script>

<template>
  <div style="margin-top: 20px;">
    <h3 class="section-title">{{ t('comments.title') }}</h3>

    <div class="comment-form">
      <textarea v-model="newComment" :placeholder="t('comments.placeholder')" rows="2"></textarea>
      <button @click="onSubmit" :disabled="submitting || !newComment.trim()">
        {{ submitting ? '...' : t('comments.add') }}
      </button>
    </div>

    <div v-if="loading" class="loading" style="padding:20px">{{ t('common.loading') }}</div>
    <div v-else-if="!comments.length" style="color:var(--text2);font-size:.85rem;padding:10px 0;">
      {{ t('comments.empty') }}
    </div>
    <div v-else>
      <div v-for="c in comments" :key="c.id" class="comment-item">
        <div class="comment-date">{{ c.created_at?.substring(0, 16).replace('T', ' ') || '' }}</div>
        <template v-if="editingId === c.id">
          <textarea v-model="editText" style="width:100%;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.15);color:var(--text);border-radius:6px;padding:6px 10px;font-size:.85rem;min-height:50px;"></textarea>
          <div class="comment-actions">
            <button @click="saveEdit(c)">{{ t('common.save') }}</button>
            <button @click="cancelEdit">{{ t('common.cancel') }}</button>
          </div>
        </template>
        <template v-else>
          <div class="comment-body">{{ c.body }}</div>
          <div class="comment-actions">
            <button @click="startEdit(c)">{{ t('common.edit') }}</button>
            <button @click="onDelete(c)">{{ t('common.delete') }}</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>
