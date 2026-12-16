<script setup lang="ts">
import { getQuizzesByBook, getExercisesByBook } from '~/data/quizzes'

const props = defineProps<{ book: BookId }>()
const info = BOOKS[props.book]

const { data: chapters } = await useAsyncData(`book-${props.book}-chapters`, () =>
  queryCollection('chapters')
    .where('book', '=', props.book)
    .order('chapter', 'ASC')
    .select('path', 'title', 'chapter', 'description', 'readingTime')
    .all(),
)

const quizzes = getQuizzesByBook(props.book)
const exercises = getExercisesByBook(props.book)
const { data: exerciseSummary } = await useBookExerciseSummary(props.book)
const chapterExerciseCount = computed(() => (exerciseSummary.value ?? []).reduce((n, c) => n + c.count, 0))

const { getQuizScore, isChapterComplete, getCompletedChapters, recordQuizAnswer } = useProgress()
const quizScore = computed(() => getQuizScore(props.book))
const completedChapters = computed(() => getCompletedChapters(props.book))

const activeTab = ref<'chapters' | 'quizzes' | 'exercises'>('chapters')
const tabs = computed(() => [
  { id: 'chapters' as const, label: `Chapters (${chapters.value?.length ?? 0})` },
  { id: 'quizzes' as const, label: `Questions (${quizzes.length})` },
  { id: 'exercises' as const, label: `Worksheets (${exercises.length})` },
])

function statusFor(n: number) {
  return useVerification(chapterId(props.book, n))?.status ?? 'unverified'
}

useHead({ title: `${info.title} | Governed by Design` })
</script>

<template>
  <div>
    <section class="bg-ink text-white py-14">
      <div class="container-page">
        <nav class="flex items-center gap-2 text-sm text-ink-200 mb-6" aria-label="Breadcrumb">
          <NuxtLink to="/" class="hover:text-white">Home</NuxtLink>
          <span>/</span>
          <NuxtLink to="/series" class="hover:text-white">UK Banking</NuxtLink>
          <span>/</span>
          <span class="text-gold-300">{{ info.title }}</span>
        </nav>

        <div class="flex items-start gap-6">
          <div class="w-20 h-24 border border-gold/60 rounded-sm flex items-center justify-center flex-shrink-0 bg-ink-900">
            <span class="font-sans font-semibold tracking-wider text-2xl text-gold-300">{{ info.prefix }}</span>
          </div>
          <div>
            <p class="eyebrow text-gold-300 mb-2">Governed by Design &middot; UK Banking</p>
            <h1 class="text-4xl md:text-5xl font-semibold text-white mb-4">{{ info.title }}</h1>
            <p class="text-ink-100 max-w-2xl mb-3">{{ info.description }}</p>
            <p class="text-ink-200 text-sm"><strong class="text-ink-100">For:</strong> {{ info.audience }}</p>
          </div>
        </div>

        <div class="mt-8 grid grid-cols-3 gap-4 max-w-lg">
          <div class="bg-ink-900/60 rounded-md p-3 text-center">
            <div class="text-2xl font-semibold">{{ completedChapters.length }}</div>
            <div class="text-xs text-ink-200">Chapters read</div>
          </div>
          <div class="bg-ink-900/60 rounded-md p-3 text-center">
            <div class="text-2xl font-semibold">{{ quizScore.correct }}/{{ quizScore.total }}</div>
            <div class="text-xs text-ink-200">Questions correct</div>
          </div>
          <NuxtLink :to="`${info.path}/exercises`" class="bg-ink-900/60 rounded-md p-3 text-center hover:bg-ink-900 focus-visible:outline-gold-300">
            <div class="text-2xl font-semibold">{{ chapterExerciseCount }}</div>
            <div class="text-xs text-ink-200 underline decoration-gold-300 underline-offset-2">Exercises</div>
          </NuxtLink>
        </div>
      </div>
    </section>

    <section class="py-8 bg-white border-b border-ink-100">
      <div class="container-page">
        <h2 class="text-2xl mb-4">Structure</h2>
        <div class="grid sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          <div v-for="section in info.sections" :key="section.title" class="bg-paper border border-ink-100 rounded-md p-3">
            <p class="text-xs text-gold-600 font-medium mb-1">Chapters {{ section.chapters }}</p>
            <h3 class="font-sans font-semibold text-ink-900 text-sm mb-1">{{ section.title }}</h3>
            <p class="text-xs text-gray-600">{{ section.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <section class="bg-white border-b border-ink-100">
      <div class="container-page">
        <nav class="flex gap-8" role="tablist">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            role="tab"
            :aria-selected="activeTab === tab.id"
            :class="[
              'py-4 px-1 border-b-2 font-medium text-sm transition-colors',
              activeTab === tab.id ? 'border-gold text-ink' : 'border-transparent text-gray-500 hover:text-ink',
            ]"
            @click="activeTab = tab.id"
          >
            {{ tab.label }}
          </button>
        </nav>
      </div>
    </section>

    <section class="py-8">
      <div class="container-page">
        <div v-if="activeTab === 'chapters'">
          <div v-if="chapters && chapters.length > 0" class="space-y-3">
            <NuxtLink
              v-for="c in chapters"
              :key="c.path"
              :to="c.path"
              class="block card p-4 hover:border-gold hover:shadow-sm transition-all"
            >
              <div class="flex items-start gap-4">
                <div
                  :class="[
                    'w-11 h-11 rounded-md flex items-center justify-center flex-shrink-0 font-serif text-lg',
                    isChapterComplete(book, c.chapter) ? 'bg-emerald-50 text-emerald-700' : 'bg-ink-50 text-ink',
                  ]"
                >
                  {{ c.chapter ? `${info.prefix}-${c.chapter}` : 'Intro' }}
                </div>
                <div class="flex-1 min-w-0">
                  <div class="flex flex-wrap items-center gap-2 mb-1">
                    <h3 class="font-sans font-semibold text-ink-900">{{ c.title }}</h3>
                    <StatusBadge v-if="c.chapter" :status="statusFor(c.chapter)" />
                  </div>
                  <p v-if="c.description" class="text-sm text-gray-600 line-clamp-2">{{ tidyLatex(c.description) }}</p>
                  <div class="mt-2 text-xs text-gray-500">
                    <span v-if="c.readingTime">{{ c.readingTime }} min read</span>
                    <span v-if="isChapterComplete(book, c.chapter)"> &middot; read</span>
                  </div>
                </div>
              </div>
            </NuxtLink>
          </div>

          <div v-else class="text-center py-12 text-gray-500">
            <p>No chapters found. Generate the content from the LaTeX sources first:</p>
            <code class="mt-2 inline-block text-sm bg-white border border-ink-100 px-3 py-2 rounded">npm run build:content</code>
          </div>
        </div>

        <div v-if="activeTab === 'quizzes'" class="space-y-4">
          <Quiz v-for="quiz in quizzes" :key="quiz.id" :question="quiz" @answer="(id: string, _a: number | boolean, ok: boolean) => recordQuizAnswer(id, ok)" />
        </div>

        <div v-if="activeTab === 'exercises'" class="space-y-6">
          <p class="text-sm text-gray-600">
            Interactive checklists and case studies. The end-of-chapter exercises, with hints, model answers and labs,
            are at the end of each chapter and listed on the
            <NuxtLink :to="`${info.path}/exercises`" class="text-ink underline decoration-gold underline-offset-2">exercises page</NuxtLink>.
          </p>
          <Exercise v-for="exercise in exercises" :key="exercise.id" :exercise="exercise" />
        </div>
      </div>
    </section>
  </div>
</template>
