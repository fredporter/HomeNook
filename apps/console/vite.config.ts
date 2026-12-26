import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { existsSync } from 'fs'
import { resolve } from 'path'

// USX tokens have one home: MarkSmith packages/usx-tokens (formerly uCore).
// HomeNook consumes them through this alias and never vendors a copy.
function tokenRoot() {
  const candidates = [
    process.env.USX_TOKENS,
    resolve(__dirname, '../../../uCore/packages/usx-tokens'),
    resolve(__dirname, '../../../MarkSmith/packages/usx-tokens'),
    resolve(__dirname, '../../packages/usx-tokens'),
  ].filter((path): path is string => Boolean(path))
  const found = candidates.find((path) => existsSync(resolve(path, 'usx-prose.css')))
  if (!found) {
    throw new Error(
      'USX tokens not found. Set USX_TOKENS to packages/usx-tokens, or place MarkSmith/uCore beside HomeNook.',
    )
  }
  return found
}

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
      '@udos/usx-tokens': tokenRoot(),
    },
  },
  server: {
    port: 5184,
    proxy: {
      '/api': 'http://127.0.0.1:8174',
    },
  },
})
