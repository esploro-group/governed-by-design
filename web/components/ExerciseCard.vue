<script setup lang="ts">
import type { ChapterExercise } from '~/composables/useExercises'

const props = defineProps<{ exercise: ChapterExercise }>()

const isLab = computed(() => props.exercise.type === 'lab')
const kind = computed(() => (isLab.value ? 'Lab' : 'Exercise'))
const level = computed(() => props.exercise.level.charAt(0).toUpperCase() + props.exercise.level.slice(1))

// Hints are revealed one at a time, so a reader can take only as much help as they need.
const hintsShown = ref(0)
const allHintsShown = computed(() => hintsShown.value >= props.exercise.hints.length)
const hintButton = computed(() => {
  const n = props.exercise.hints.length
  if (allHintsShown.value) return n > 1 ? 'Hide hints' : 'Hide hint'
  return hintsShown.value === 0 ? 'Show hint' : 'Show another hint'
})
function toggleHints() {
  hintsShown.value = allHintsShown.value ? 0 : hintsShown.value + 1
}

const showAnswer = ref(false)

const titleId = computed(() => `${props.exercise.id}-title`)
const hintsId = computed(() => `${props.exercise.id}-hints`)
const answerId = computed(() => `${props.exercise.id}-answer`)
</script>

<template>
  <article
    :id="exercise.id"
    :aria-labelledby="titleId"
    :class="['card p-5 sm:p-6 scroll-mt-24', isLab ? 'border-l-4 border-l-gold' : 'border-l-4 border-l-ink']"
  >
    <header class="mb-4">
      <p class="eyebrow mb-1">{{ kind }} {{ exercise.label }}</p>
      <h3 :id="titleId" class="text-xl sm:text-2xl mb-1">{{ exercise.title }}</h3>
      <p class="text-sm text-gray-500">
        {{ level }} &middot; about {{ exercise.minutes }} minutes &middot; {{ EXERCISE_TYPE_LABELS[exercise.type].toLowerCase() }}
      </p>
    </header>

    <div class="prose prose-sm sm:prose-base max-w-none exercise-md" v-html="exercise.prompt" />

    <div v-if="exercise.lab" class="mt-5 rounded-md border border-gold-200 bg-gold-50 p-4 text-sm">
      <h4 class="font-sans text-ink-900 mb-3">Run this lab</h4>
      <dl class="space-y-3">
        <div>
          <dt class="font-medium text-ink-900">Companion code</dt>
          <dd>
            <a :href="exercise.lab.url" target="_blank" rel="noopener" class="text-ink underline decoration-gold underline-offset-2 hover:text-gold-700 break-all">
              <code>{{ exercise.lab.path }}</code>
              <span class="sr-only"> (opens on GitHub in a new tab)</span>
            </a>
          </dd>
        </div>
        <div>
          <dt class="font-medium text-ink-900">From the repository root, run</dt>
          <dd><pre class="mt-1 overflow-x-auto rounded bg-white border border-ink-100 p-3 text-xs"><code>{{ exercise.lab.run }}</code></pre></dd>
        </div>
        <div>
          <dt class="font-medium text-ink-900">Goal</dt>
          <dd class="exercise-md" v-html="exercise.lab.goal" />
        </div>
        <div v-if="exercise.lab.requires.length">
          <dt class="font-medium text-ink-900">Needs</dt>
          <dd>{{ exercise.lab.requires.join(', ') }}</dd>
        </div>
      </dl>
      <div class="mt-4 flex flex-wrap items-center gap-3">
        <a :href="CODESPACES_URL" target="_blank" rel="noopener" class="btn-primary">
          Open in Codespaces<span class="sr-only"> (opens in a new tab)</span>
        </a>
        <a :href="exercise.lab.url" target="_blank" rel="noopener" class="btn-outline">
          View code on GitHub<span class="sr-only"> (opens in a new tab)</span>
        </a>
      </div>
      <p class="mt-3 text-xs text-gray-600">
        The codespace has everything the labs need, and they run offline with no API keys.
        To work locally, open the repository in VS Code with the dev container in <code>.devcontainer/</code>.
      </p>
    </div>

    <p class="mt-4 text-xs text-gray-500">
      <span class="font-medium">See:</span> {{ exercise.references.join('; ') }}.
      <span v-if="exercise.credit"> Contributed by {{ exercise.credit }}.</span>
    </p>

    <div class="mt-4 flex flex-wrap gap-2">
      <button
        v-if="exercise.hints.length"
        type="button"
        class="btn-outline"
        :aria-expanded="hintsShown > 0"
        :aria-controls="hintsId"
        @click="toggleHints"
      >
        {{ hintButton }}
        <span v-if="!allHintsShown && exercise.hints.length > 1" class="text-xs text-gray-500">({{ hintsShown + 1 }} of {{ exercise.hints.length }})</span>
      </button>
      <button
        type="button"
        class="btn-outline"
        :aria-expanded="showAnswer"
        :aria-controls="answerId"
        @click="showAnswer = !showAnswer"
      >
        {{ showAnswer ? 'Hide answer' : 'Show answer' }}
      </button>
    </div>

    <div v-if="exercise.hints.length" :id="hintsId" aria-live="polite">
      <ol v-if="hintsShown > 0" class="mt-4 space-y-2 rounded-md bg-ink-50 p-4 text-sm list-none">
        <li v-for="(hint, i) in exercise.hints.slice(0, hintsShown)" :key="i">
          <span class="font-medium text-ink-900">Hint {{ i + 1 }}.</span> <span class="exercise-md" v-html="hint" />
        </li>
      </ol>
    </div>

    <div :id="answerId" :hidden="!showAnswer" class="mt-4 rounded-md border border-emerald-200 bg-emerald-50/60 p-4">
      <h4 class="font-sans text-emerald-900 mb-2">{{ exercise.type === 'reflection' ? 'What a strong answer covers' : 'Model answer' }}</h4>
      <div class="prose prose-sm sm:prose-base max-w-none exercise-md" v-html="exercise.answer" />
    </div>
  </article>
</template>
