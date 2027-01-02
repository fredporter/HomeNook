<script setup lang="ts">
/**
 * Automation Surface — Home Assistant scenes, entities, and controls
 */
import { onMounted } from 'vue'
import { useAutomationStore } from '@/stores/automation'
import UIcon from '@/skills/atoms/UIcon.vue'

const auto = useAutomationStore()

onMounted(() => {
  auto.fetchStatus()
})
</script>

<template>
  <div class="surface hn-frame">
    <div class="surface__header">
      <h1 class="surface__title">Automation</h1>
      <p class="surface__description">Home Assistant — devices, scenes, and automations</p>
    </div>

    <div class="surface__content">
      <div v-if="auto.loading" class="usx-flex-center hn-state">
        <div class="hn-spinner" role="status" aria-label="Loading automation"></div>
      </div>

      <div v-else-if="!auto.scenes.length && !auto.entities.length" class="usx-card hn-state">
        <UIcon name="bolt" />
        <p class="hn-muted">Home Assistant not connected.</p>
        <p class="hn-muted">
          Configure your HA bridge in Settings.
        </p>
      </div>

      <template v-else>
        <section>
          <h2 class="surface__panel-title">Scenes</h2>
          <div class="usx-page usx-page--3col hn-frame">
            <button
              v-for="scene in auto.scenes"
              :key="scene.id"
              class="hn-launcher__tile hn-scene-tile"
              :class="{ 'hn-launcher__tile--focused': scene.active, 'hn-scene-tile--active': scene.active }"
              type="button"
              @click="auto.activateScene(scene.id)"
            >
              <UIcon :name="scene.icon || 'stars'" />
              <div class="hn-strong">{{ scene.name }}</div>
              <div v-if="scene.active" class="hn-muted">Active</div>
            </button>
          </div>
        </section>

        <section>
          <h2 class="surface__panel-title">Devices</h2>
          <div class="usx-page usx-page--3col hn-frame">
            <button
              v-for="entity in auto.entities"
              :key="entity.id"
              class="usx-card hn-entity-card"
              type="button"
              @click="auto.toggleEntity(entity.id)"
            >
              <div class="usx-flex-between">
                <div>
                  <div class="hn-strong">{{ entity.name }}</div>
                  <div class="hn-muted">{{ entity.state }}</div>
                </div>
                <span class="usx-badge" :class="entity.state === 'on' || entity.state === 'playing' ? 'usx-badge--success' : ''">
                  <UIcon :name="entity.state === 'on' ? 'toggle_on' : 'toggle_off'" />
                  {{ entity.state }}
                </span>
              </div>
            </button>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>
