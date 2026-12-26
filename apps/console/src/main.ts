/**
 * HomeNook Console — Vue 3 entry point
 * Living-room media + automation control surface
 */
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { router } from './router'
import { useDisplayStore } from './stores/display'

// CSS imports: USX tokens → themes → standard → prose → home-nest.
// Tokens resolve through the `@udos/usx-tokens` alias in vite.config.ts.
import '@udos/usx-tokens/tokens/tokens-color.css'
import '@udos/usx-tokens/tokens/tokens-components.css'
import '@udos/usx-tokens/tokens/tokens-spacing.css'
import '@udos/usx-tokens/tokens/tokens-touch.css'
import '@udos/usx-tokens/tokens/tokens-typography.css'
import '@udos/usx-tokens/tokens/tokens-layout.css'
import '@udos/usx-tokens/tokens/tokens-elements.css'
import '@udos/usx-tokens/themes/light.css'
import '@udos/usx-tokens/themes/dark.css'
import '@udos/usx-tokens/usx-standard.css'
import '@udos/usx-tokens/usx-prose.css'
import '@udos/usx-tokens/home-nest/console-grid.css'
import '@udos/usx-tokens/home-nest/controller-focus.css'
import '@udos/usx-tokens/home-nest/media-player.css'
import '@udos/usx-tokens/home-nest/display-profiles.css'
// Restore the shared type and touch scales after the ten-foot profile,
// then apply console recipe layout. Display rule: one type size.
import '@udos/usx-tokens/tokens/tokens-typography.css'
import '@udos/usx-tokens/tokens/tokens-touch.css'
import '@udos/usx-tokens/tokens/tokens-elements.css'
import './styles/console.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)
useDisplayStore(pinia).start()
app.mount('#app')
