<script setup lang="ts">
/**
 * Now Playing Surface — media controls after Play from a title.
 */
import { useMediaStore } from '@/stores/media'
import { useRouter } from 'vue-router'
import UIcon from '@/skills/atoms/UIcon.vue'

const media = useMediaStore()
const router = useRouter()
</script>

<template>
  <div class="surface hn-frame">
    <div class="surface__header">
      <h1 class="surface__title">Now Playing</h1>
      <p class="surface__description" v-if="media.nowPlaying">
        {{ media.nowPlaying.type === 'movie' ? 'Movie' : media.nowPlaying.type === 'tv' ? 'TV Show' : 'Music' }}
      </p>
    </div>

    <div class="surface__content hn-now-stage">
      <div class="hn-now-artwork">
        <img
          v-if="media.nowPlaying?.poster"
          class="hn-poster-card__art"
          :src="media.nowPlaying.poster"
          :alt="media.nowPlaying.title"
        />
        <div v-else-if="media.nowPlaying" class="hn-poster-fallback" role="img" :aria-label="media.nowPlaying.title">
          <span class="hn-poster-fallback__title">{{ media.nowPlaying.title }}</span>
        </div>
        <UIcon v-else name="music_note" />
      </div>

      <h2 class="hn-now-title">
        {{ media.nowPlaying?.title ?? 'Nothing playing' }}
      </h2>
      <p v-if="media.nowPlaying?.subtitle" class="hn-muted">
        {{ media.nowPlaying.subtitle }}
      </p>
    </div>

    <div class="surface__footer hn-now-footer">
      <div class="hn-seek hn-now-seek">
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
      <div class="hn-transport hn-transport--stage">
        <button class="hn-transport__btn" type="button" aria-label="Previous">
          <UIcon name="skip_previous" />
        </button>
        <button
          class="hn-transport__btn hn-transport__btn--play hn-transport__btn--hero"
          type="button"
          :aria-label="media.isPlaying ? 'Pause' : 'Play'"
          @click="media.togglePlay()"
        >
          <UIcon :name="media.isPlaying ? 'pause' : 'play_arrow'" />
        </button>
        <button class="hn-transport__btn" type="button" aria-label="Next">
          <UIcon name="skip_next" />
        </button>
      </div>
      <button class="usx-btn usx-btn--secondary" type="button" @click="router.push('/media')">
        <UIcon name="arrow_back" /> Back to Library
      </button>
    </div>
  </div>
</template>
