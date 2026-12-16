<script setup lang="ts">
import type { BookId } from '~/utils/links'

const props = defineProps<{ chapterId: string | null, book: BookId }>()
const { data } = await useChapterExercises(() => props.chapterId)

const count = computed(() => data.value?.exercises.length ?? 0)
const labs = computed(() => data.value?.labs ?? 0)
</script>

<template>
  <section v-if="data && count" class="mt-14" aria-labelledby="exercises-heading">
    <div class="flex flex-wrap items-end justify-between gap-3 mb-2">
      <h2 id="exercises-heading" class="text-3xl">Exercises</h2>
      <NuxtLink :to="`/${book}/exercises`" class="text-sm text-ink underline decoration-gold underline-offset-2 hover:text-gold-600">
        All exercises in this book
      </NuxtLink>
    </div>
    <div class="rule-gold mb-4" />
    <p class="text-gray-600 mb-6">
      {{ count }} exercise{{ count > 1 ? 's' : '' }}<template v-if="labs">, including {{ labs }} hands-on lab{{ labs > 1 ? 's' : '' }},</template>
      taking about {{ data.minutes }} minutes in all. Each prompt gives every input you need.
      Try it first; the hints and model answer stay hidden until you ask for them.
      <template v-if="labs">Labs run offline with no API keys, in GitHub Codespaces or the repository's dev container.</template>
    </p>
    <div class="space-y-6">
      <ExerciseCard v-for="exercise in data.exercises" :key="exercise.id" :exercise="exercise" />
    </div>
    <p class="mt-6 text-sm text-gray-500">
      Answers are model answers or marking guides, not the only acceptable response. Found a mistake, or have a better
      exercise from practice? Edit
      <a :href="repoFileUrl(`exercises/${book}/${chapterId}.yml`)" target="_blank" rel="noopener" class="text-ink underline decoration-gold underline-offset-2 hover:text-gold-600"><code>exercises/{{ book }}/{{ chapterId }}.yml</code></a>
      or report it with the error form above.
    </p>
  </section>
</template>
