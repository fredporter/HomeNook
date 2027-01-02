<script setup lang="ts">
/**
 * Settings Surface — connections, display preferences, and system status.
 */
import { onMounted, ref } from 'vue'
import { useSettingsStore } from '@/stores/settings'
import { useDisplayStore, type CodeFaceId, type FaceId, type ThemeMode } from '@/stores/display'
import UIcon from '@/skills/atoms/UIcon.vue'

const store = useSettingsStore()
const display = useDisplayStore()

const jfUrl = ref('')
const jfKey = ref('')
const haUrl = ref('')
const haToken = ref('')
const showJfForm = ref(false)
const showHaForm = ref(false)

onMounted(async () => {
  await store.fetchSettings()
  jfUrl.value = store.jellyfin.url
  haUrl.value = store.homeAssistant.url
})

async function connectJellyfin() {
  store.clearMessages()
  await store.saveConnection('jellyfin', jfUrl.value, jfKey.value)
  if (!store.error) {
    jfKey.value = ''
    showJfForm.value = false
  }
}

async function connectHA() {
  store.clearMessages()
  await store.saveConnection('home_assistant', haUrl.value, haToken.value)
  if (!store.error) {
    haToken.value = ''
    showHaForm.value = false
  }
}

function onTheme(event: Event) {
  display.setThemeMode((event.target as HTMLSelectElement).value as ThemeMode)
}

function onInterfaceFont(event: Event) {
  display.interfaceFont = (event.target as HTMLSelectElement).value as FaceId
}

function onReadingFont(event: Event) {
  display.readingFont = (event.target as HTMLSelectElement).value as FaceId
}

function onCodeFace(event: Event) {
  display.codeFace = (event.target as HTMLSelectElement).value as CodeFaceId
}
</script>

<template>
  <div class="surface hn-frame">
    <div class="surface__header">
      <h1 class="surface__title">Settings</h1>
      <p class="surface__description">System configuration and connections</p>
    </div>

    <div class="surface__content">
      <section class="hn-settings-section">
          <h2 class="surface__panel-title">Display</h2>
          <div class="usx-page usx-page--2col hn-frame hn-frame--double">
            <div class="usx-card">
              <div class="hn-settings-title">Colour scheme</div>
              <label class="hn-field">
                <span class="hn-field__label">Light, dark, or system</span>
                <span class="usx-picker">
                  <select class="usx-input" :value="display.themeMode" @change="onTheme">
                    <option value="light">Light</option>
                    <option value="dark">Dark</option>
                    <option value="system">System</option>
                  </select>
                  <span class="usx-picker__chevron-box" aria-hidden="true">
                    <UIcon name="expand_more" />
                  </span>
                </span>
              </label>
            </div>

            <div class="usx-card">
              <div class="hn-settings-title">Type size</div>
              <div class="hn-stepper">
                <button class="usx-btn usx-icon-button" type="button" aria-label="Decrease font size" @click="display.bumpFont(-1)">
                  <UIcon name="remove" />
                </button>
                <span>{{ display.fontSize }}</span>
                <button class="usx-btn usx-icon-button" type="button" aria-label="Increase font size" @click="display.bumpFont(1)">
                  <UIcon name="add" />
                </button>
              </div>
            </div>

            <div class="usx-card">
              <div class="hn-settings-title">Icon size</div>
              <div class="hn-stepper">
                <button class="usx-btn usx-icon-button" type="button" aria-label="Decrease icon size" @click="display.bumpIcon(-1)">
                  <UIcon name="remove" />
                </button>
                <span>{{ display.iconSize }}</span>
                <button class="usx-btn usx-icon-button" type="button" aria-label="Increase icon size" @click="display.bumpIcon(1)">
                  <UIcon name="add" />
                </button>
              </div>
            </div>

            <div class="usx-card">
              <div class="hn-settings-title">Interface font</div>
              <label class="hn-field">
                <span class="hn-field__label">Inter, Merriweather, or JetBrains Mono</span>
                <span class="usx-picker">
                  <select class="usx-input" :value="display.interfaceFont" @change="onInterfaceFont">
                    <option value="inter">Inter</option>
                    <option value="merriweather">Merriweather</option>
                    <option value="jetbrains-mono">JetBrains Mono</option>
                  </select>
                  <span class="usx-picker__chevron-box" aria-hidden="true">
                    <UIcon name="expand_more" />
                  </span>
                </span>
              </label>
            </div>

            <div class="usx-card">
              <div class="hn-settings-title">Reading font</div>
              <label class="hn-field">
                <span class="hn-field__label">Used by overview prose</span>
                <span class="usx-picker">
                  <select class="usx-input" :value="display.readingFont" @change="onReadingFont">
                    <option value="inter">Inter</option>
                    <option value="merriweather">Merriweather</option>
                    <option value="jetbrains-mono">JetBrains Mono</option>
                  </select>
                  <span class="usx-picker__chevron-box" aria-hidden="true">
                    <UIcon name="expand_more" />
                  </span>
                </span>
              </label>
            </div>

            <div class="usx-card">
              <div class="hn-settings-title">Prose code face</div>
              <label class="hn-field">
                <span class="hn-field__label">JetBrains Mono, Press Start 2P, or Bedstead</span>
                <span class="usx-picker">
                  <select class="usx-input" :value="display.codeFace" @change="onCodeFace">
                    <option value="jetbrains-mono">JetBrains Mono</option>
                    <option value="press-start-2p">Press Start 2P</option>
                    <option value="bedstead">Bedstead</option>
                  </select>
                  <span class="usx-picker__chevron-box" aria-hidden="true">
                    <UIcon name="expand_more" />
                  </span>
                </span>
              </label>
            </div>
          </div>
        </section>

      <div v-if="store.error" class="usx-card hn-banner">
        <UIcon name="error" />
        <span>{{ store.error }}</span>
        <button class="usx-btn usx-btn--secondary" type="button" aria-label="Dismiss error" @click="store.clearMessages()">Close</button>
      </div>
      <div v-if="store.success" class="usx-card hn-banner">
        <UIcon name="check_circle" />
        <span>{{ store.success }}</span>
      </div>

      <div v-if="store.loading" class="usx-flex-center hn-state">
        <div class="hn-spinner" role="status" aria-label="Loading settings"></div>
      </div>

      <template v-else>
        <section class="hn-settings-section">
          <h2 class="surface__panel-title">Connections</h2>

          <div class="usx-page usx-page--2col hn-frame hn-frame--double">
            <div class="usx-card">
              <div class="hn-settings-head">
                <div class="hn-settings-identity">
                  <div class="hn-settings-icon" :class="store.jellyfin.api_key_set ? 'hn-settings-icon--connected' : ''">
                    <UIcon name="dns" />
                  </div>
                  <div>
                    <div class="hn-settings-title">Media Server (Jellyfin)</div>
                    <div class="hn-muted">
                      {{ store.jellyfin.api_key_set
                        ? `Connected · ${store.jellyfin.api_key_preview}`
                        : 'Not connected' }}
                    </div>
                  </div>
                </div>
                <span
                  class="usx-badge"
                  :class="store.jellyfin.api_key_set ? 'usx-badge--success' : ''"
                >
                  {{ store.jellyfin.api_key_set ? 'Online' : 'Offline' }}
                </span>
              </div>

              <div v-if="showJfForm" class="hn-form">
                <label class="hn-field">
                  <span class="hn-field__label">Jellyfin URL</span>
                  <input
                    v-model="jfUrl"
                    type="text"
                    class="usx-input"
                    placeholder="http://localhost:8096"
                  />
                </label>
                <label class="hn-field">
                  <span class="hn-field__label">API Key</span>
                  <input
                    v-model="jfKey"
                    type="password"
                    class="usx-input"
                    placeholder="Paste your Jellyfin API key"
                  />
                </label>
                <div class="hn-field-hint">
                  Get your key at Dashboard → API Keys in Jellyfin.
                  <a href="http://localhost:8096/web/#/apikeys.html" target="_blank">Open Jellyfin Dashboard</a>
                </div>
                <div class="usx-flex-row usx-gap-sm">
                  <button class="usx-btn usx-btn--primary" type="button" :disabled="store.saving" @click="connectJellyfin">
                    {{ store.saving ? 'Connecting...' : 'Connect' }}
                  </button>
                  <button class="usx-btn usx-btn--secondary" type="button" @click="showJfForm = false">Cancel</button>
                </div>
              </div>

              <button
                v-if="!showJfForm"
                class="usx-btn usx-btn--secondary hn-connect-btn"
                type="button"
                @click="showJfForm = true"
              >
                {{ store.jellyfin.api_key_set ? 'Reconfigure' : 'Connect Jellyfin' }}
              </button>
            </div>

            <div class="usx-card">
              <div class="hn-settings-head">
                <div class="hn-settings-identity">
                  <div class="hn-settings-icon" :class="store.homeAssistant.token_set ? 'hn-settings-icon--connected' : ''">
                    <UIcon name="hub" />
                  </div>
                  <div>
                    <div class="hn-settings-title">Home Assistant</div>
                    <div class="hn-muted">
                      {{ store.homeAssistant.token_set
                        ? `Connected · ${store.homeAssistant.token_preview}`
                        : 'Not connected' }}
                    </div>
                  </div>
                </div>
                <span
                  class="usx-badge"
                  :class="store.homeAssistant.token_set ? 'usx-badge--success' : ''"
                >
                  {{ store.homeAssistant.token_set ? 'Online' : 'Offline' }}
                </span>
              </div>

              <div v-if="showHaForm" class="hn-form">
                <label class="hn-field">
                  <span class="hn-field__label">Home Assistant URL</span>
                  <input
                    v-model="haUrl"
                    type="text"
                    class="usx-input"
                    placeholder="http://localhost:8123"
                  />
                </label>
                <label class="hn-field">
                  <span class="hn-field__label">Long-Lived Access Token</span>
                  <input
                    v-model="haToken"
                    type="password"
                    class="usx-input"
                    placeholder="Paste your HA token"
                  />
                </label>
                <div class="hn-field-hint">
                  Create a token at Profile → Security → Long-Lived Access Tokens in HA.
                  <a href="http://localhost:8123/profile" target="_blank">Open HA Profile</a>
                </div>
                <div class="usx-flex-row usx-gap-sm">
                  <button class="usx-btn usx-btn--primary" type="button" :disabled="store.saving" @click="connectHA">
                    {{ store.saving ? 'Connecting...' : 'Connect' }}
                  </button>
                  <button class="usx-btn usx-btn--secondary" type="button" @click="showHaForm = false">Cancel</button>
                </div>
              </div>

              <button
                v-if="!showHaForm"
                class="usx-btn usx-btn--secondary hn-connect-btn"
                type="button"
                @click="showHaForm = true"
              >
                {{ store.homeAssistant.token_set ? 'Reconfigure' : 'Connect Home Assistant' }}
              </button>
            </div>
          </div>
        </section>

        <section>
          <h2 class="surface__panel-title">System</h2>
          <div class="usx-page usx-page--2col hn-frame hn-frame--double">
            <div class="usx-card">
              <div class="hn-settings-identity">
                <div class="hn-settings-icon">
                  <UIcon name="wifi" />
                </div>
                <div>
                  <div class="hn-settings-title">Network</div>
                  <div class="hn-muted">LAN: 192.168.1.42 · Connected</div>
                </div>
              </div>
            </div>

            <div class="usx-card">
              <div class="hn-settings-identity">
                <div class="hn-settings-icon">
                  <UIcon name="desktop_windows" />
                </div>
                <div>
                  <div class="hn-settings-title">Display</div>
                  <div class="hn-muted">1080p @ 60Hz · HDMI-1</div>
                </div>
              </div>
            </div>

            <div class="usx-card">
              <div class="hn-settings-identity">
                <div class="hn-settings-icon">
                  <UIcon name="volume_up" />
                </div>
                <div>
                  <div class="hn-settings-title">Audio</div>
                  <div class="hn-muted">HDMI Output · Stereo</div>
                </div>
              </div>
            </div>

            <div class="usx-card">
              <div class="hn-settings-identity">
                <div class="hn-settings-icon">
                  <UIcon name="info" />
                </div>
                <div>
                  <div class="hn-settings-title">Version</div>
                  <div class="hn-muted">
                    HomeNook v0.1.0 · Linux
                  </div>
                  <div class="hn-muted">
                    Config: {{ store.envFileExists ? 'environment.env' : 'none (env vars)' }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>
