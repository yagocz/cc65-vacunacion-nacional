import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En desarrollo las llamadas a /api y /ws se reenvian al contenedor de la
// API, de modo que el navegador ve un unico origen y no hay que relajar
// las politicas de seguridad durante el desarrollo.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://localhost:8090', changeOrigin: true },
      '/ws': { target: 'ws://localhost:8090', ws: true },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    // La biblioteca de gráficos pesa algo más de 500 KB sin comprimir
    // (unos 160 KB con gzip) y se sirve en su propio fragmento, de modo
    // que el aviso por omisión de Vite no aporta información útil aquí.
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        // Separar las librerías del código propio: el navegador puede
        // cachear React y Recharts entre despliegues, y ningún fragmento
        // supera el umbral que Vite considera problemático.
        manualChunks: {
          react: ['react', 'react-dom'],
          graficos: ['recharts'],
        },
      },
    },
  },
})
