<script setup lang="ts">
/**
 * Launcher Surface — catalogue of living-room destinations.
 */
import { onMounted, ref, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useMediaStore } from '@/stores/media'
import { useAutomationStore } from '@/stores/automation'
import { useSettingsStore } from '@/stores/settings'
import UIcon from '@/skills/atoms/UIcon.vue'

const router = useRouter()
const media = useMediaStore()
const auto = useAutomationStore()
const settings = useSettingsStore()

const clock = ref('')
let clockInterval: ReturnType<typeof setInterval> | null = null

const tiles = [
  { id: 'media', icon: 'movie', label: 'Media Library', tone: 'info', path: '/media', hint: 'Movies, TV, Music' },
  { id: 'tv', icon: 'live_tv', label: 'TV Guide', tone: 'success', path: '/tv', hint: 'Live TV & DVR' },
  { id: 'automation', icon: 'bolt', label: 'Automation', tone: 'warning', path: '/automation', hint: 'Scenes & Devices' },
  { id: 'settings', icon: 'settings', label: 'Settings', tone: 'accent', path: '/settings', hint: 'Network, Display, Audio' },
]

function updateClock() {
  const now = new Date()
  clock.value = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

onMounted(() => {
  media.fetchLibrary()
  auto.fetchStatus()
  settings.fetchSettings()
  updateClock()
  clockInterval = setInterval(updateClock, 30_000)
})

onUnmounted(() => {
  if (clockInterval) clearInterval(clockInterval)
})
</script>

<template>
  <div class="hn-launcher-shell usx-page usx-page--1col hn-frame">
    <div class="hn-launcher-status usx-page__span-full">
      <div class="usx-flex-row usx-gap-sm">
        <span v-if="settings.jellyfin.api_key_set" class="usx-badge usx-badge--success">
          <UIcon name="dns" /> Jellyfin
        </span>
        <span v-else class="usx-badge hn-badge--offline">
          <UIcon name="dns" /> No Media
        </span>
        <span v-if="settings.homeAssistant.token_set" class="usx-badge usx-badge--success">
          <UIcon name="hub" /> HA
        </span>
        <span v-else class="usx-badge hn-badge--offline">
          <UIcon name="hub" /> No HA
        </span>
      </div>
      <div class="hn-launcher-clock">
        <UIcon name="schedule" />
        {{ clock }}
      </div>
    </div>

    <div class="hn-launcher usx-page__span-full">
      <button
        v-for="tile in tiles"
        :key="tile.id"
        class="hn-launcher__tile"
        type="button"
        @click="router.push(tile.path)"
      >
        <div class="hn-launcher__tile-icon" :class="`hn-launcher__tile-icon--${tile.tone}`">
          <UIcon :name="tile.icon" />
        </div>
        <div class="hn-launcher__tile-label">{{ tile.label }}</div>
        <div class="hn-launcher__tile-hint">
          {{ tile.hint }}
        </div>
      </button>
    </div>

    <div v-if="media.nowPlaying" class="hn-continue-watching usx-page__span-full">
      <h2 class="surface__panel-title">Now Playing</h2>
      <button class="usx-card hn-continue-card" type="button" @click="router.push('/now-playing')">
        <div class="usx-flex-row">
          <div class="hn-continue-icon">
            <UIcon name="play_circle" />
          </div>
          <div>
            <div class="hn-strong">{{ media.nowPlaying.title }}</div>
            <div class="hn-muted">
              {{ media.isPlaying ? 'Playing' : 'Paused' }} · {{ media.progress.toFixed(0) }}%
            </div>
          </div>
        </div>
      </button>
    </div>
  </div>
</template>
