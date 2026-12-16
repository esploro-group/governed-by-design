<script setup lang="ts">
import Fuse from 'fuse.js'

interface SearchResult {
  path: string
  title: string
  book: BookId
  chapter: number
  description?: string
  content?: string
}

const searchQuery = ref('')
const results = ref<SearchResult[]>([])
const isLoading = ref(false)
const searchIndex = ref<Fuse<SearchResult> | null>(null)

// Load search index (under the app's base path, e.g. /governed-by-design/ on Pages)
const baseURL = useRuntimeConfig().app.baseURL
onMounted(async () => {
  try {
    const response = await fetch(`${baseURL.replace(/\/?$/, '/')}search-index.json`)
    if (response.ok) {
      const data = await response.json()
      searchIndex.value = new Fuse(data, {
        keys: [
          { name: 'title', weight: 2 },
          { name: 'description', weight: 1.5 },
          { name: 'content', weight: 1 },
        ],
        threshold: 0.3,
        includeMatches: true,
        ignoreLocation: true,
        minMatchCharLength: 2,
      })
    }
  } catch (error) {
    console.error('Failed to load search index:', error)
  }
})

// Perform search
const performSearch = () => {
  if (!searchQuery.value.trim() || !searchIndex.value) {
    results.value = []
    return
  }

  isLoading.value = true

  const searchResults = searchIndex.value.search(searchQuery.value)
  results.value = searchResults.slice(0, 20).map(result => result.item)

  isLoading.value = false
}

// Debounced search
let searchTimeout: ReturnType<typeof setTimeout>
watch(searchQuery, () => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(performSearch, 200)
})

const bookColors = {
  governance: { bg: 'bg-ink-100', text: 'text-ink', name: 'Governance & Risk' },
  architecture: { bg: 'bg-gold-100', text: 'text-gold-700', name: 'Architecture & Strategy' },
  implementation: { bg: 'bg-ink-900', text: 'text-gold-200', name: 'Implementation & Operations' },
}

const getBookColor = (book: string) => bookColors[book as keyof typeof bookColors] || bookColors.governance

useHead({
  title: 'Search | Governed by Design',
})
</script>

<template>
  <div class="min-h-screen">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <!-- Header -->
      <div class="text-center mb-10">
        <h1 class="text-4xl font-semibold mb-4">Search</h1>
        <p class="text-gray-600">
          Search the three books of the UK Banking volume.
        </p>
      </div>

      <!-- Search Input -->
      <div class="mb-8">
        <div class="relative">
          <svg
            class="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search for topics, regulations, patterns..."
            class="w-full pl-12 pr-4 py-4 text-lg border border-gray-300 rounded-lg bg-white focus:ring-2 focus:ring-gold focus:border-gold outline-none"
            autofocus
          />
        </div>
      </div>

      <!-- Results -->
      <div v-if="searchQuery && results.length > 0" class="space-y-4">
        <p class="text-sm text-gray-500">
          Found {{ results.length }} result{{ results.length === 1 ? '' : 's' }}
        </p>

        <div class="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
          <NuxtLink
            v-for="result in results"
            :key="result.path"
            :to="result.path"
            class="block p-4 hover:bg-gray-50 transition-colors"
          >
            <div class="flex items-start gap-4">
              <div class="flex-1">
                <div class="flex items-center gap-2 mb-1">
                  <span
                    :class="[
                      'text-xs font-medium px-2 py-0.5 rounded-full',
                      getBookColor(result.book).bg,
                      getBookColor(result.book).text,
                    ]"
                  >
                    {{ getBookColor(result.book).name }}
                  </span>
                  <span class="text-xs text-gray-500">
                    {{ result.chapter ? `Chapter ${chapterId(result.book, result.chapter)}` : 'Introduction' }}
                  </span>
                </div>
                <h3 class="font-semibold text-gray-900 mb-1">
                  {{ result.title }}
                </h3>
                <p v-if="result.description" class="text-sm text-gray-600 line-clamp-2">
                  {{ tidyLatex(result.description) }}
                </p>
              </div>
              <svg
                class="w-5 h-5 text-gray-400 flex-shrink-0"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M9 5l7 7-7 7"
                />
              </svg>
            </div>
          </NuxtLink>
        </div>
      </div>

      <!-- No results -->
      <div
        v-else-if="searchQuery && !isLoading"
        class="text-center py-12 text-gray-500"
      >
        <svg
          class="w-12 h-12 mx-auto mb-4 text-gray-300"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            stroke-linecap="round"
            stroke-linejoin="round"
            stroke-width="2"
            d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <p>No results found for "{{ searchQuery }}"</p>
        <p class="text-sm mt-2">Try different keywords or browse the books directly.</p>
      </div>

      <!-- Initial state -->
      <div v-else-if="!searchQuery" class="text-center py-12">
        <div class="grid md:grid-cols-3 gap-4 mt-8">
          <div class="bg-white rounded-lg border border-gray-200 p-4">
            <h3 class="font-sans font-medium text-ink-900 mb-2">Regulation</h3>
            <ul class="text-sm text-gray-600 space-y-1">
              <li>
                <button @click="searchQuery = 'Consumer Duty'" class="hover:text-ink-600">
                  Consumer Duty
                </button>
              </li>
              <li>
                <button @click="searchQuery = 'SS1/23'" class="hover:text-ink-600">
                  SS1/23 model risk
                </button>
              </li>
              <li>
                <button @click="searchQuery = 'kill switch'" class="hover:text-ink-600">
                  Kill switch
                </button>
              </li>
            </ul>
          </div>

          <div class="bg-white rounded-lg border border-gray-200 p-4">
            <h3 class="font-sans font-medium text-ink-900 mb-2">Technical patterns</h3>
            <ul class="text-sm text-gray-600 space-y-1">
              <li>
                <button @click="searchQuery = 'pipeline'" class="hover:text-ink-600">
                  Pipeline pattern
                </button>
              </li>
              <li>
                <button @click="searchQuery = 'policy enforcement'" class="hover:text-ink-600">
                  Policy enforcement
                </button>
              </li>
              <li>
                <button @click="searchQuery = 'RAG'" class="hover:text-ink-600">
                  RAG implementation
                </button>
              </li>
            </ul>
          </div>

          <div class="bg-white rounded-lg border border-gray-200 p-4">
            <h3 class="font-sans font-medium text-ink-900 mb-2">Case studies</h3>
            <ul class="text-sm text-gray-600 space-y-1">
              <li>
                <button @click="searchQuery = 'payment agent'" class="hover:text-ink-600">
                  Payment agent
                </button>
              </li>
              <li>
                <button @click="searchQuery = 'KYC agent'" class="hover:text-ink-600">
                  KYC agent
                </button>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
