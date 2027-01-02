<script setup lang="ts">
/**
 * TV Guide Surface — EPG schedule grid with live data from Jellyfin Live TV.
 */
import { onMounted } from 'vue'
import { useTVStore } from '@/stores/tv'
import UIcon from '@/skills/atoms/UIcon.vue'

const tv = useTVStore()

onMounted(() => {
  tv.fetchGuide()
})
</script>

<template>
  <div class="surface hn-frame">
    <div class="surface__header">
      <h1 class="surface__title">TV Guide</h1>
      <p class="surface__description" v-if="tv.liveOnline">
        {{ tv.channels.length }} channels · Live
      </p>
      <p class="surface__description" v-else>
        No Live TV tuner configured. Connect a Jellyfin tuner to see channels.
      </p>
    </div>

    <div v-if="tv.loading" class="usx-flex-center hn-state">
      <div class="hn-spinner" role="status" aria-label="Loading TV guide"></div>
    </div>

    <div v-else-if="!tv.channels.length" class="usx-flex-center hn-state">
      <div>
        <UIcon name="live_tv" />
        <p>No Live TV channels found.</p>
        <p class="hn-muted">Connect a TV tuner in Jellyfin to populate this guide.</p>
      </div>
    </div>

    <template v-else>
      <div class="hn-tv-guide" data-usx-scroll-exception="table">
        <div class="hn-tv-guide__timebar">
          <div class="hn-tv-guide__channel-name"></div>
          <div
            v-for="h in ['18:00', '18:30', '19:00', '19:30', '20:00', '20:30', '21:00']"
            :key="h"
            class="hn-tv-guide__slot"
          >
            {{ h }}
          </div>
        </div>

        <div class="hn-tv-guide__channels">
          <div v-for="ch in tv.channels" :key="ch.id" class="hn-tv-guide__channel-row">
            <div class="hn-tv-guide__channel-name">
              <UIcon name="live_tv" /> {{ ch.number ? ch.number + ' ' : '' }}{{ ch.name }}
            </div>
            <template v-if="tv.getProgrammesForChannel(ch.id).length">
              <button
                v-for="prog in tv.getProgrammesForChannel(ch.id)"
                :key="prog.id"
                class="hn-tv-guide__program"
                type="button"
                :title="prog.overview"
              >
                <span class="hn-tv-guide__program-title">{{ prog.title }}</span>
                <span class="hn-tv-guide__program-time">{{ prog.time }}</span>
              </button>
            </template>
            <div v-else class="hn-tv-guide__program hn-tv-guide__program--empty">
              <div class="hn-tv-guide__program-title">No programme data</div>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
