import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'SUPPLEMENTRX_API_')
  const api = env.SUPPLEMENTRX_API_URL || 'http://127.0.0.1:8000'
  const proxy = { '/v1': api, '/health': api }

  return {
    plugins: [react(), tailwindcss()],
    server: { host: '127.0.0.1', proxy },
    preview: { host: '127.0.0.1', proxy },
  }
})
