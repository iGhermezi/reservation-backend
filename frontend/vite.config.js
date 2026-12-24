import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'

const file = (p) => fileURLToPath(new URL(p, import.meta.url))

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // آدرس بک‌اند؛ اگر فرق دارد در فایل .env بنویس: BACKEND_URL=...
  const backend = env.BACKEND_URL || 'http://127.0.0.1:8000'
  const proxy = {
    '/api': { target: backend, changeOrigin: true },
    '/media': { target: backend, changeOrigin: true },
  }

  const input = { main: file('./index.html') }
  if (existsSync(file('./panel/index.html'))) input.panel = file('./panel/index.html')

  return {
    plugins: [vue()],
    server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy },
    preview: { proxy },
    build: { rolldownOptions: { input } },
  }
})
