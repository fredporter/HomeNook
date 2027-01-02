<script setup lang="ts">
/**
 * Media Browser Surface — poster catalogue, then the title document to the right.
 * Play continues into Now Playing as the named playback flow.
 */
import { onMounted, computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMediaStore, type MediaItem } from '@/stores/media'
import MediaDetailSurface from '@/surfaces/MediaDetailSurface.vue'
import UIcon from '@/skills/atoms/UIcon.vue'

const route = useRoute()
const router = useRouter()
const media = useMediaStore()

const activeCategory = ref('all')
const openId = computed(() => {
  const id = route.params.id
  return typeof id === 'string' && id.length ? id : ''
})

const filteredItems = computed(() => {
  if (activeCategory.value === 'all') return media.items
  return media.items.filter((item) => item.type === activeCategory.value)
})

onMounted(() => {
  media.fetchLibrary()
})

function openDetail(item: MediaItem) {
  router.push(`/media/${encodeURIComponent(item.id)}`)
}
</script>

<template>
  <div class="surface hn-media-surface hn-frame">
    <div class="surface__header">
      <h1 class="surface__title">Media Library</h1>
      <p class="surface__description" v-if="media.categories.length">
        {{ media.categories.map(c => `${c.label} (${c.count})`).join(' · ') }}
      </p>
      <p class="surface__description" v-else>
        Connected to Jellyfin · Browse your library
      </p>
    </div>

    <div class="usx-tabs" v-if="media.categories.length" role="tablist" aria-label="Media categories">
      <button
        v-for="cat in [{ id: 'all', label: 'All' }, ...media.categories]"
        :key="cat.id"
        class="usx-tab"
        type="button"
        role="tab"
        :aria-selected="activeCategory === cat.id"
        :class="{ 'usx-tab--active': activeCategory === cat.id }"
        @click="activeCategory = cat.id"
      >
        {{ cat.label }}
      </button>
    </div>

    <div class="hn-media-flow" :class="{ 'hn-media-flow--open': Boolean(openId) }">
      <div class="hn-media-catalogue">
        <div v-if="media.loading" class="usx-flex-center hn-state">
          <div class="hn-spinner" role="status" aria-label="Loading media"></div>
        </div>

        <div v-else-if="!filteredItems.length" class="usx-flex-center hn-state">
          <div>
            <UIcon name="movie" />
            <p>No media found. Add content to your Jellyfin library.</p>
          </div>
        </div>

        <div v-else class="hn-poster-wall" :class="{ 'hn-poster-wall--open': Boolean(openId) }">
          <button
            v-for="item in filteredItems"
            :key="item.id"
            class="hn-poster-card"
            type="button"
            :aria-current="item.id === openId ? 'true' : undefined"
            @click="openDetail(item)"
          >
            <div class="hn-poster-card__image" :class="{ 'hn-poster-card__image--art': Boolean(item.poster) }">
              <img
                v-if="item.poster"
                class="hn-poster-card__art"
                :src="item.poster"
                :alt="item.title"
              />
              <div v-else class="hn-poster-fallback" role="img" :aria-label="item.title">
                <span class="hn-poster-fallback__title">{{ item.title }}</span>
              </div>
            </div>
            <div class="hn-poster-card__meta">
              <div class="hn-poster-card__title">{{ item.title }}</div>
              <div class="hn-poster-card__subtitle" v-if="item.year">{{ item.year }} · {{ item.rating ?? 'NR' }}</div>
            </div>
          </button>
        </div>
      </div>

      <MediaDetailSurface v-if="openId" />
    </div>
  </div>
</template>
