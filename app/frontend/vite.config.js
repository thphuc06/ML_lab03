import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Backend chỉ cho phép (CORS) http://localhost:5173. strictPort: cổng bận thì báo lỗi ngay,
    // thay vì tự nhảy sang 5174 rồi mọi lời gọi API bị chặn mà khó hiểu vì sao.
    port: 5173,
    strictPort: true,
  },
})
