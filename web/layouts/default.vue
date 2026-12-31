<script setup lang="ts">
const route = useRoute()

const navigation = [
  { name: 'Governance', title: 'Governance & Risk', path: '/governance' },
  { name: 'Architecture', title: 'Architecture & Strategy', path: '/architecture' },
  { name: 'Implementation', title: 'Implementation & Operations', path: '/implementation' },
  { name: 'Tools', title: 'Tools and open-source projects', path: '/tools' },
  { name: 'Series', path: '/series' },
  { name: 'Contribute', path: '/contribute' },
  { name: 'Credits', path: '/credits' },
  { name: 'Glossary', path: '/glossary' },
]

const isActive = (path: string) => route.path.startsWith(path)
const mobileMenuOpen = ref(false)
watch(() => route.path, () => { mobileMenuOpen.value = false })
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <a href="#main" class="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 btn-gold">Skip to content</a>

    <header class="bg-ink-900 text-white sticky top-0 z-40 border-b border-gold/30">
      <div class="container-page">
        <div class="flex justify-between items-center h-16 gap-6">
          <NuxtLink to="/" class="flex items-center gap-3 shrink-0">
            <EsploroMark class="w-8 h-8" />
            <span class="leading-tight">
              <span class="block font-serif text-xl text-white">Governed by Design</span>
              <span class="block text-[10px] uppercase tracking-[0.22em] text-gold-300">Esploro Group Press</span>
            </span>
          </NuxtLink>

          <nav class="hidden lg:flex items-center gap-5" aria-label="Main">
            <NuxtLink
              v-for="item in navigation"
              :key="item.path"
              :to="item.path"
              :title="item.title"
              class="nav-link text-sm"
              :class="{ 'nav-link-active': isActive(item.path) }"
            >
              {{ item.name }}
            </NuxtLink>
          </nav>

          <div class="flex items-center gap-2">
            <NuxtLink to="/search" class="p-2 text-ink-100 hover:text-white" aria-label="Search">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </NuxtLink>
            <button
              class="lg:hidden p-2 text-ink-100 hover:text-white"
              :aria-expanded="mobileMenuOpen"
              aria-label="Toggle menu"
              @click="mobileMenuOpen = !mobileMenuOpen"
            >
              <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path v-if="!mobileMenuOpen" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
                <path v-else stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        <nav v-if="mobileMenuOpen" class="lg:hidden py-3 border-t border-ink-600" aria-label="Main (mobile)">
          <NuxtLink
            v-for="item in navigation"
            :key="item.path"
            :to="item.path"
            class="block py-2 nav-link"
            :class="{ 'nav-link-active': isActive(item.path) }"
          >
            {{ item.title || item.name }}
          </NuxtLink>
        </nav>
      </div>
    </header>

    <main id="main" class="flex-1">
      <slot />
    </main>

    <footer class="bg-ink-900 text-ink-200 pt-12 pb-8 border-t-2 border-gold">
      <div class="container-page">
        <div class="grid gap-10 md:grid-cols-4">
          <div class="md:col-span-2">
            <div class="flex items-center gap-3 mb-3">
              <EsploroMark class="w-7 h-7" />
              <span class="font-serif text-xl text-white">Governed by Design</span>
            </div>
            <p class="text-sm max-w-md">
              A series from Esploro Group Press on building AI agent platforms that meet financial regulation.
              The UK Banking volume is a draft and has not yet been verified by practitioners.
              Nothing here is legal or regulatory advice.
            </p>
          </div>

          <div>
            <h2 class="font-sans text-xs font-semibold uppercase tracking-wider text-gold-300 mb-3">UK Banking</h2>
            <ul class="space-y-2 text-sm">
              <li v-for="b in BOOK_LIST" :key="b.id">
                <NuxtLink :to="b.path" class="hover:text-white">{{ b.title }}</NuxtLink>
              </li>
            </ul>
          </div>

          <div>
            <h2 class="font-sans text-xs font-semibold uppercase tracking-wider text-gold-300 mb-3">Project</h2>
            <ul class="space-y-2 text-sm">
              <li><NuxtLink to="/series" class="hover:text-white">Series and volumes</NuxtLink></li>
              <li><NuxtLink to="/tools" class="hover:text-white">Tools</NuxtLink></li>
              <li><NuxtLink to="/controls" class="hover:text-white">Controls</NuxtLink></li>
              <li><NuxtLink to="/contribute" class="hover:text-white">Contribute</NuxtLink></li>
              <li><NuxtLink to="/credits" class="hover:text-white">Credits</NuxtLink></li>
              <li><NuxtLink to="/glossary" class="hover:text-white">Glossary</NuxtLink></li>
              <li><a :href="REPO_URL" class="hover:text-white">Source on GitHub</a></li>
              <li><a href="https://www.esploro.group" class="hover:text-white">esploro.group</a></li>
            </ul>
          </div>
        </div>

        <div class="border-t border-ink-600 mt-10 pt-6 text-xs space-y-2">
          <p>
            Book text and web content are licensed under
            <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" class="underline hover:text-white" rel="license">CC BY-NC-SA 4.0</a>.
            Code is licensed under
            <a href="https://www.apache.org/licenses/LICENSE-2.0" class="underline hover:text-white" rel="license">Apache-2.0</a>.
            Contributors keep their copyright.
          </p>
          <p>&copy; 2026 Skelf Research Limited and contributors. Published by Esploro Group Press. Practitioners' views are their own and not their employers'.</p>
        </div>
      </div>
    </footer>
  </div>
</template>
