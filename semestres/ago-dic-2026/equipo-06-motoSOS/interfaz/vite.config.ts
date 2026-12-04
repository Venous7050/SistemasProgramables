/*
 * PROYECTO: MotoSOS
 * MATERIA: Sistemas Programables
 * INTEGRANTES:
 * Alan Mauricio Martínez Coronado — 23240005
 * Emmanuel Alejandro García Silva — 23240007
 * Cristobal Guerrero Fernandez — 23240014
 * OBJETIVO: Configurar compilación, pruebas y proxy local de la aplicación Vite.
 */
import { fileURLToPath, URL } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'
import { defineConfig } from 'vitest/config'
import { createBridgeProxy } from './server/bridge-proxy.mjs'
import { runtimeConfig } from './server/runtime-config.mjs'
import { installWebLifecycle } from './server/web-lifecycle.mjs'
import type { ViteDevServer } from 'vite'

const localGatewayPlugin = () => ({
  name: 'motosos-local-gateway',
  configureServer(server: ViteDevServer) {
    if (process.env.VITEST) return
    server.middlewares.use(createBridgeProxy())
    installWebLifecycle(server)
  },
  configurePreviewServer(server: {
    middlewares: { use: (fn: ReturnType<typeof createBridgeProxy>) => void }
  }) {
    if (process.env.VITEST) return
    server.middlewares.use(createBridgeProxy())
  },
})

export default defineConfig({
  server: {
    host: '127.0.0.1',
    port: runtimeConfig().webPort,
    strictPort: true,
    fs: {
      deny: [
        '.env',
        '.env.*',
        '*.{crt,pem}',
        '**/.git/**',
        '**/.private-evidence/**',
        '**/evidencias/**',
        '**/secrets/**',
        '**/.runtime/**',
        '**/logs/**',
      ],
    },
  },
  plugins: [
    localGatewayPlugin(),
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'prompt',
      includeAssets: ['icons/icon-192.png', 'icons/icon-512.png', 'icons/motosos.svg'],
      manifest: {
        name: 'MotoSOS Web',
        short_name: 'MotoSOS',
        description: 'Monitoreo autorizado del ecosistema Moto-SOS.',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        orientation: 'portrait-primary',
        background_color: '#080c12',
        theme_color: '#080c12',
        lang: 'es-MX',
        categories: ['utilities', 'safety'],
        icons: [
          { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          {
            src: '/icons/icon-maskable-512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
      },
      workbox: {
        cleanupOutdatedCaches: true,
        navigateFallback: '/index.html',
        globPatterns: ['**/*.{js,css,html,svg,png,woff2}'],
        globIgnores: [
          '**/three-vendor-*.js',
          '**/charts-vendor-*.js',
          '**/HelmetScene-*.js',
          '**/DeviceMap-*.js',
          '**/DeviceMap-*.css',
        ],
        runtimeCaching: [
          {
            urlPattern: ({ url, request }) =>
              request.headers.has('Authorization') ||
              /^\/(?:api|evidence|camera)\//.test(url.pathname) ||
              /(^|\.)googleapis\.com$/.test(url.hostname) ||
              /(^|\.)firebaseio\.com$/.test(url.hostname) ||
              /(^|\.)firebaseapp\.com$/.test(url.hostname),
            handler: 'NetworkOnly',
          },
          {
            urlPattern: ({ url, sameOrigin }) =>
              sameOrigin && /^\/assets\/.+-[\w-]+\.(?:js|css)$/.test(url.pathname),
            handler: 'CacheFirst',
            options: {
              cacheName: 'motosos-code-assets-v1',
              expiration: { maxEntries: 60, maxAgeSeconds: 30 * 86400 },
            },
          },
          {
            urlPattern: ({ url }) => /^(?:[abc]\.)?tile\.openstreetmap\.org$/.test(url.hostname),
            handler: 'NetworkFirst',
            options: {
              cacheName: 'motosos-map-tiles',
              expiration: { maxEntries: 30, maxAgeSeconds: 60 * 60 },
              networkTimeoutSeconds: 3,
            },
          },
        ],
      },
      devOptions: { enabled: false },
    }),
  ],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  build: {
    sourcemap: true,
    rolldownOptions: {
      output: {
        strictExecutionOrder: true,
        codeSplitting: {
          groups: [
            {
              name: 'three-vendor',
              test: /node_modules[\\/](@react-three|three)[\\/]/,
              priority: 40,
              maxSize: 400_000,
            },
            {
              name: 'firebase-vendor',
              test: /node_modules[\\/](@firebase|firebase)[\\/]/,
              priority: 30,
              maxSize: 350_000,
            },
            {
              name: 'react-vendor',
              test: /node_modules[\\/](react|react-dom|react-router|react-router-dom)[\\/]/,
              priority: 20,
            },
            {
              name: 'charts-vendor',
              test: /node_modules[\\/]recharts[\\/]/,
              priority: 15,
              maxSize: 300_000,
            },
          ],
        },
      },
    },
  },
  test: {
    environment: 'jsdom',
    maxWorkers: 2,
    setupFiles: ['./tests/setup.ts'],
    exclude: [
      'tests/e2e/**',
      '**/node_modules/**',
      'functions/**',
      'dist/**',
      '.lan-dist/**',
      '.private-evidence/**',
    ],
    css: true,
    coverage: { reporter: ['text', 'html'], exclude: ['src/main.tsx'] },
  },
})
