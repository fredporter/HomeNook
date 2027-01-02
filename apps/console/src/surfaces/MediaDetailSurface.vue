<script setup lang="ts">
/**
 * Media Detail panel — document opened to the right of the poster catalogue.
 */
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMediaStore, type MediaItem } from '@/stores/media'
import UIcon from '@/skills/atoms/UIcon.vue'

const route = useRoute()
const router = useRouter()
const media = useMediaStore()

const item = ref<MediaItem | null>(null)
const loading = ref(true)
const overview = ref('')
const genres = ref<string[]>([])

const API = 'http://localhost:7890'

async function loadItem(id: string) {
  loading.value = true
  item.value = null
  overview.value = ''
  genres.value = []
  if (!id) {
    loading.value = false
    return
  }

  const local = media.items.find((entry) => entry.id === id) ?? null
  if (local) item.value = local

  try {
    const res = await fetch(`${API}/api/library/media/${encodeURIComponent(id)}`)
    const data = await res.json()
    if (data.error) {
      loading.value = false
      return
    }
    item.value = {
      id: data.id,
      title: data.title,
      type: data.type,
      year: data.year,
      rating: data.rating,
      poster: typeof data.poster === 'string' && data.poster.trim() ? data.poster : undefined,
      subtitle: data.subtitle,
    }
    overview.value = data.overview || ''
    genres.value = data.genres || []
  } catch (e) {
    console.warn('Media detail fetch failed:', e)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadItem(String(route.params.id || ''))
})

watch(
  () => route.params.id,
  (id) => {
    loadItem(String(id || ''))
  },
)

function play() {
  if (item.value) {
    media.play(item.value)
    router.push('/now-playing')
  }
}

function goBack() {
  router.push('/media')
}
</script>

<template>
  <div class="hn-media-document">
    <div class="hn-media-document__chrome">
      <button class="usx-btn usx-btn--secondary" type="button" @click="goBack">
        <UIcon name="arrow_back" />
        Back
      </button>
      <h2 class="surface__panel-title">{{ loading ? 'Loading...' : (item?.title ?? 'Title unavailable') }}</h2>
      <button
        v-if="item && !loading"
        class="usx-btn usx-btn--primary hn-play-btn"
        type="button"
        @click="play"
      >
        <UIcon name="play_arrow" />
        Play
      </button>
    </div>

    <div v-if="loading" class="usx-flex-center hn-state">
      <div class="hn-spinner" role="status" aria-label="Loading title"></div>
    </div>

    <div v-else-if="!item" class="usx-card hn-state">
      <UIcon name="error" />
      <p class="hn-muted">Media item not found.</p>
    </div>

    <div v-else class="hn-detail-layout usx-page usx-page--2col hn-frame hn-frame--double">
      <div class="hn-detail-poster">
        <div v-if="item.poster" class="hn-poster-img">
          <img :src="item.poster" :alt="item.title" />
        </div>
        <div v-else class="hn-poster-fallback" role="img" :aria-label="item.title">
          <span class="hn-poster-fallback__title">{{ item.title }}</span>
        </div>
      </div>

      <div class="hn-detail-info">
        <div class="usx-flex-row usx-gap-sm">
          <span class="usx-badge usx-badge--accent">{{ item.type }}</span>
          <span v-if="item.year" class="usx-badge">{{ item.year }}</span>
          <span v-if="item.rating" class="usx-badge">{{ item.rating }}</span>
        </div>

        <div v-if="overview" class="usx-prose-frame">
          <div class="usx-prose">
            <h2>Overview</h2>
            <p>{{ overview }}</p>
          </div>
        </div>
        <div v-else class="usx-prose-frame">
          <div class="usx-prose">
            <h2>Overview</h2>
            <p>No overview is available for this title.</p>
          </div>
        </div>

        <div v-if="genres.length" class="hn-detail-genres">
          <h3 class="surface__panel-title">Genres</h3>
          <div class="usx-flex-row usx-gap-sm">
            <span v-for="g in genres" :key="g" class="usx-badge">{{ g }}</span>
          </div>
        </div>

      </div>
    </div>
  </div>
</template>
