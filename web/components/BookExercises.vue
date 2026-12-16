<script setup lang="ts">
import type { BookId } from '~/utils/links'

const props = defineProps<{ book: BookId }>()
const info = BOOKS[props.book]
const { data: chapters } = await useBookExerciseSummary(props.book)

const totals = computed(() => {
  const list = chapters.value ?? []
  return {
    exercises: list.reduce((n, c) => n + c.count, 0),
    labs: list.reduce((n, c) => n + c.labs, 0),
    minutes: list.reduce((n, c) => n + c.minutes, 0),
  }
})

useHead({ title: `Exercises: ${info.title} | Governed by Design` })
</script>

<template>
  <div class="bg-paper">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <nav class="flex flex-wrap items-center gap-2 text-sm text-gray-500 mb-8" aria-label="Breadcrumb">
        <NuxtLink to="/" class="hover:text-ink">Home</NuxtLink>
        <span aria-hidden="true">/</span>
        <NuxtLink :to="info.path" class="hover:text-ink">{{ info.title }}</NuxtLink>
        <span aria-hidden="true">/</span>
        <span class="text-ink-900" aria-current="page">Exercises</span>
      </nav>

      <header class="mb-8">
        <p class="eyebrow mb-2">{{ info.title }}</p>
        <h1 class="text-4xl md:text-5xl font-semibold mb-4">Exercises</h1>
        <div class="rule-gold mb-4" />
        <p class="text-gray-600">
          {{ totals.exercises }} exercises<template v-if="totals.labs">, including {{ totals.labs }} hands-on labs</template>,
          at the end of every chapter. Each has a model answer, and most have hints, hidden until you ask for them.
          The same exercises are in the PDF, with the hints and answers in an appendix.
        </p>
        <div v-if="totals.labs" class="mt-4 flex flex-wrap items-center gap-3">
          <a :href="CODESPACES_URL" target="_blank" rel="noopener" class="btn-primary">
            Open the labs in Codespaces<span class="sr-only"> (opens in a new tab)</span>
          </a>
          <span class="text-sm text-gray-600">Offline, no API keys. Or use the dev container in <code>.devcontainer/</code>.</span>
        </div>
      </header>

      <table class="w-full text-sm bg-white border border-ink-100 rounded-lg overflow-hidden">
        <caption class="sr-only">Exercises per chapter</caption>
        <thead class="bg-ink-50 text-left text-ink-900">
          <tr>
            <th scope="col" class="px-4 py-2 font-semibold">Chapter</th>
            <th scope="col" class="px-4 py-2 font-semibold text-right">Exercises</th>
            <th scope="col" class="px-4 py-2 font-semibold text-right">Labs</th>
            <th scope="col" class="px-4 py-2 font-semibold text-right hidden sm:table-cell">Minutes</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in chapters" :key="c.id" class="border-t border-ink-100">
            <th scope="row" class="px-4 py-2 text-left font-normal">
              <NuxtLink :to="`${c.path}#exercises-heading`" class="text-ink hover:text-gold-600 underline decoration-ink-200 underline-offset-2">
                <span class="font-medium">{{ c.id }}</span> {{ c.title }}
              </NuxtLink>
            </th>
            <td class="px-4 py-2 text-right tabular-nums">{{ c.count }}</td>
            <td class="px-4 py-2 text-right tabular-nums">{{ c.labs || '' }}</td>
            <td class="px-4 py-2 text-right tabular-nums hidden sm:table-cell">{{ c.minutes }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
