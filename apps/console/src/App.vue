<script setup lang="ts">
/**
 * HomeNook Console — App Shell
 * Topbar, viewport, now-playing bar, and button hints overlay
 */
import { onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useNavigationStore } from '@/stores/navigation'
import { useMediaStore } from '@/stores/media'
import { useDisplayStore } from '@/stores/display'
import { useController } from '@/input/useController'
import UIcon from '@/skills/atoms/UIcon.vue'

const router = useRouter()
const nav = useNavigationStore()
const media = useMediaStore()
const display = useDisplayStore()
const { handleGamepadInput } = useController()

function navigate(path: string) {
  nav.push(path)
  router.push(path)
}

function isTabActive(path: string) {
  const current = router.currentRoute.value.path
  if (path === '/') return current === '/'
  if (path === '/media') return current === '/media' || current.startsWith('/media/') || current === '/now-playing'
  return current === path || current.startsWith(path + '/')
}

onMounted(() => {
  media.fetchLibrary()
})

function onKeydown(e: KeyboardEvent) {
  if (document.activeElement?.tagName === 'INPUT' || document.activeElement?.tagName === 'TEXTAREA') return

  switch (e.key) {
    case 'Escape':
    case 'Backspace': {
      const back = nav.pop()
      router.push(back)
      break
    }
    case 'h': navigate('/'); break
    case 'm': navigate('/media'); break
    case 't': navigate('/tv'); break
    case 'p': media.togglePlay(); break
    case 'a': navigate('/automation'); break
    case 's': navigate('/settings'); break
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div class="hn-stage">
    <div class="hn-console" @gamepadinput="handleGamepadInput">
      <header class="hn-console__topbar usx-topbar">
        <div class="hn-console__brandbar">
          <div class="hn-brand">
            <UIcon name="nest_eco_leaf" />
            <span>HomeNook</span>
          </div>

          <div class="hn-topbar-actions">
            <button
              class="usx-btn usx-icon-button"
              type="button"
              :aria-label="display.resolvedTheme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'"
              @click="display.cycleTheme()"
            >
              <UIcon :name="display.resolvedTheme === 'dark' ? 'light_mode' : 'dark_mode'" />
            </button>
          </div>
        </div>

        <nav class="usx-tabs hn-console__tabs" aria-label="Surface navigation">
          <button
            v-for="route in [
              { path: '/', icon: 'home', label: 'Home' },
              { path: '/media', icon: 'movie', label: 'Media' },
              { path: '/tv', icon: 'live_tv', label: 'TV' },
              { path: '/automation', icon: 'bolt', label: 'Auto' },
              { path: '/settings', icon: 'settings', label: 'Settings' },
            ]"
            :key="route.path"
            class="usx-tab"
            :class="{ 'usx-tab--active': isTabActive(route.path) }"
            @click="navigate(route.path)"
          >
            <UIcon :name="route.icon" />
            <span>{{ route.label }}</span>
          </button>
        </nav>
      </header>

      <main class="hn-console__viewport">
        <router-view />
      </main>

      <div
        class="hn-now-playing"
        :class="{ 'hn-now-playing--idle': !media.nowPlaying }"
      >
        <div class="hn-now-playing__artwork">
          <UIcon :name="media.nowPlaying ? 'album' : 'music_note'" />
        </div>

        <div class="hn-now-playing__info">
          <div class="hn-now-playing__title">
            {{ media.nowPlaying?.title ?? 'Nothing playing' }}
          </div>
          <div class="hn-now-playing__artist" v-if="media.nowPlaying">
            {{ media.nowPlaying.subtitle ?? '' }}
          </div>
        </div>

        <div class="hn-transport">
          <button class="hn-transport__btn" type="button" title="Previous" aria-label="Previous">
            <UIcon name="skip_previous" />
          </button>
          <button
            class="hn-transport__btn hn-transport__btn--play"
            type="button"
            :aria-label="media.isPlaying ? 'Pause' : 'Play'"
            @click="media.togglePlay()"
          >
            <UIcon :name="media.isPlaying ? 'pause' : 'play_arrow'" />
          </button>
          <button class="hn-transport__btn" type="button" title="Next" aria-label="Next">
            <UIcon name="skip_next" />
          </button>
        </div>

        <div class="hn-seek">
          <progress
            class="hn-seek-meter"
            max="100"
            :value="media.progress"
            aria-label="Playback progress"
          />
          <div class="hn-seek__time">
            <span>{{ media.currentTime }}</span>
            <span>{{ media.duration }}</span>
          </div>
        </div>

        <div class="hn-volume">
          <button class="hn-volume__btn" type="button" title="Mute" aria-label="Mute">
            <UIcon name="volume_up" />
          </button>
          <input
            type="range"
            class="hn-volume__slider"
            :value="media.volume"
            @input="media.setVolume(Number(($event.target as HTMLInputElement).value))"
            min="0"
            max="100"
            aria-label="Volume"
          />
        </div>
      </div>

      <div v-if="nav.showButtonHints" class="hn-button-hints">
        <div class="hn-button-hint">
          <div class="hn-button-hint__key hn-button-hint__key--a">A</div>
          <div class="hn-button-hint__label">Select</div>
        </div>
        <div class="hn-button-hint">
          <div class="hn-button-hint__key hn-button-hint__key--b">B</div>
          <div class="hn-button-hint__label">Back</div>
        </div>
        <div class="hn-button-hint">
          <div class="hn-button-hint__key hn-button-hint__key--x">X</div>
          <div class="hn-button-hint__label">Info</div>
        </div>
        <div class="hn-button-hint">
          <div class="hn-button-hint__key hn-button-hint__key--y">Y</div>
          <div class="hn-button-hint__label">Menu</div>
        </div>
      </div>
    </div>
  </div>
</template>
