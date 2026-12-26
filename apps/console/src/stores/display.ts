/**
 * Display preferences for the hosted console.
 * Follows docs/USX-DISPLAY-RULE.md: standardised type, plus/minus,
 * Inter / Merriweather / JetBrains Mono, Prose code faces, light/dark/system.
 */
import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'

export type ThemeMode = 'light' | 'dark' | 'system'
export type FaceId = 'inter' | 'merriweather' | 'jetbrains-mono'
export type CodeFaceId = 'jetbrains-mono' | 'press-start-2p' | 'bedstead'

const STORAGE_KEY = 'homenook-display'
const FONT_MIN = 12
const FONT_MAX = 24
const ICON_MIN = 16
const ICON_MAX = 40
const FONT_DEFAULT = 16
const ICON_DEFAULT = 24

const FACE_STACK: Record<FaceId, string> = {
  inter: "var(--usx-font-family-sans)",
  merriweather: "var(--usx-font-family-serif)",
  'jetbrains-mono': "var(--usx-font-family-mono)",
}

const CODE_STACK: Record<CodeFaceId, string> = {
  'jetbrains-mono': "var(--usx-font-family-mono)",
  'press-start-2p': "var(--usx-font-family-press-start)",
  bedstead: "var(--usx-font-family-bedstead)",
}

interface StoredDisplay {
  themeMode: ThemeMode
  interfaceFont: FaceId
  readingFont: FaceId
  codeFace: CodeFaceId
  fontSize: number
  iconSize: number
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value))
}

function readStored(): StoredDisplay {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) {
      return {
        themeMode: 'system',
        interfaceFont: 'inter',
        readingFont: 'merriweather',
        codeFace: 'jetbrains-mono',
        fontSize: FONT_DEFAULT,
        iconSize: ICON_DEFAULT,
      }
    }
    const parsed = JSON.parse(raw) as Partial<StoredDisplay>
    return {
      themeMode: parsed.themeMode === 'light' || parsed.themeMode === 'dark' || parsed.themeMode === 'system'
        ? parsed.themeMode
        : 'system',
      interfaceFont: parsed.interfaceFont === 'merriweather' || parsed.interfaceFont === 'jetbrains-mono'
        ? parsed.interfaceFont
        : 'inter',
      readingFont: parsed.readingFont === 'inter' || parsed.readingFont === 'jetbrains-mono'
        ? parsed.readingFont
        : 'merriweather',
      codeFace: parsed.codeFace === 'press-start-2p' || parsed.codeFace === 'bedstead'
        ? parsed.codeFace
        : 'jetbrains-mono',
      fontSize: clamp(Number(parsed.fontSize) || FONT_DEFAULT, FONT_MIN, FONT_MAX),
      iconSize: clamp(Number(parsed.iconSize) || ICON_DEFAULT, ICON_MIN, ICON_MAX),
    }
  } catch {
    return {
      themeMode: 'system',
      interfaceFont: 'inter',
      readingFont: 'merriweather',
      codeFace: 'jetbrains-mono',
      fontSize: FONT_DEFAULT,
      iconSize: ICON_DEFAULT,
    }
  }
}

function systemPrefersDark() {
  return window.matchMedia('(prefers-color-scheme: dark)').matches
}

export const useDisplayStore = defineStore('display', () => {
  const stored = readStored()
  const themeMode = ref<ThemeMode>(stored.themeMode)
  const interfaceFont = ref<FaceId>(stored.interfaceFont)
  const readingFont = ref<FaceId>(stored.readingFont)
  const codeFace = ref<CodeFaceId>(stored.codeFace)
  const fontSize = ref(stored.fontSize)
  const iconSize = ref(stored.iconSize)
  const systemDark = ref(typeof window !== 'undefined' ? systemPrefersDark() : false)

  const resolvedTheme = computed(() => {
    if (themeMode.value === 'system') return systemDark.value ? 'dark' : 'light'
    return themeMode.value
  })

  function persist() {
    const payload: StoredDisplay = {
      themeMode: themeMode.value,
      interfaceFont: interfaceFont.value,
      readingFont: readingFont.value,
      codeFace: codeFace.value,
      fontSize: fontSize.value,
      iconSize: iconSize.value,
    }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
  }

  function apply() {
    const root = document.documentElement
    root.setAttribute('data-theme', resolvedTheme.value)
    root.style.fontSize = `${fontSize.value}px`
    root.style.setProperty('--usx-icon-size', `${iconSize.value}px`)
    root.style.setProperty('--usx-font-family-ui', FACE_STACK[interfaceFont.value])
    root.style.setProperty('--usx-font-family-reading', FACE_STACK[readingFont.value])
    root.style.setProperty('--usx-font-family-code', CODE_STACK[codeFace.value])
    persist()
  }

  function setThemeMode(mode: ThemeMode) {
    themeMode.value = mode
  }

  function cycleTheme() {
    themeMode.value = resolvedTheme.value === 'dark' ? 'light' : 'dark'
  }

  function bumpFont(delta: number) {
    fontSize.value = clamp(fontSize.value + delta, FONT_MIN, FONT_MAX)
  }

  function bumpIcon(delta: number) {
    iconSize.value = clamp(iconSize.value + delta, ICON_MIN, ICON_MAX)
  }

  function start() {
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const onChange = () => {
      systemDark.value = media.matches
    }
    media.addEventListener('change', onChange)
    apply()
    watch(
      [themeMode, interfaceFont, readingFont, codeFace, fontSize, iconSize, systemDark],
      apply,
    )
  }

  return {
    themeMode,
    interfaceFont,
    readingFont,
    codeFace,
    fontSize,
    iconSize,
    resolvedTheme,
    setThemeMode,
    cycleTheme,
    bumpFont,
    bumpIcon,
    start,
  }
})
