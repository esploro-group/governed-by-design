// https://nuxt.com/docs/api/configuration/nuxt-config

// The site is served under a base path on GitHub Pages (/governed-by-design/).
// Links in app.head are not rewritten by Nuxt, so prefix them here.
const baseURL = (process.env.NUXT_APP_BASE_URL || '/').replace(/\/?$/, '/')

export default defineNuxtConfig({
  modules: [
    '@nuxt/content',
    '@nuxtjs/tailwindcss',
  ],

  // Keep the Nuxt 3 style layout (pages/, components/ ... at the web/ root).
  srcDir: '.',

  content: {
    build: {
      markdown: {
        highlight: {
          theme: { default: 'github-light' },
          langs: ['java', 'python', 'yaml', 'json', 'bash', 'typescript', 'javascript', 'sql', 'xml', 'kotlin', 'dockerfile'],
        },
      },
    },
    experimental: {
      // Use node:sqlite (Node >= 22.5) so CI needs no native build of better-sqlite3.
      sqliteConnector: 'native',
    },
  },

  tailwindcss: {
    cssPath: '~/assets/css/main.css',
  },

  app: {
    head: {
      htmlAttrs: { lang: 'en-GB' },
      title: 'Governed by Design | Esploro Group Press',
      meta: [
        { name: 'description', content: 'Governed by Design, a series from Esploro Group Press on building AI agent platforms that meet UK banking regulation. Companion reader for the UK Banking volume (draft).' },
        { name: 'theme-color', content: '#14324f' },
      ],
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: `${baseURL}favicon.svg` },
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        { rel: 'stylesheet', href: 'https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap' },
      ],
    },
  },

  nitro: {
    prerender: {
      crawlLinks: true,
      routes: [
        '/', '/series', '/controls', '/contribute', '/credits', '/glossary', '/search',
        '/governance/exercises', '/architecture/exercises', '/implementation/exercises',
      ],
    },
  },

  compatibilityDate: '2026-12-01',
})
