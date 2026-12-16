<script setup lang="ts">
import { getQuizzesByChapter, getExercisesByChapter } from '~/data/quizzes'

const props = defineProps<{ book: BookId }>()
const info = BOOKS[props.book]

const route = useRoute()
const path = computed(() => route.path.replace(/\/$/, ''))

const { data: chapter } = await useAsyncData(`chapter-${path.value}`, () =>
  queryCollection('chapters').path(path.value).first(),
)

const { data: allChapters } = await useAsyncData(`book-${props.book}-nav`, () =>
  queryCollection('chapters')
    .where('book', '=', props.book)
    .order('chapter', 'ASC')
    .select('path', 'title', 'chapter')
    .all(),
)

const currentIndex = computed(() =>
  allChapters.value?.findIndex(c => c.path === path.value) ?? -1,
)
const prevChapter = computed(() =>
  currentIndex.value > 0 ? allChapters.value?.[currentIndex.value - 1] : null,
)
const nextChapter = computed(() =>
  allChapters.value && currentIndex.value >= 0 && currentIndex.value < allChapters.value.length - 1
    ? allChapters.value[currentIndex.value + 1]
    : null,
)

const number = computed(() => chapter.value?.chapter ?? 0)
const id = computed(() => chapterId(props.book, number.value))

const issueTitle = computed(() => id.value ? `${id.value}: ${chapter.value?.title}` : `${info.title}, ${chapter.value?.title}`)
const chapterParam = computed(() => id.value ? { chapter: id.value } : {})
const verifyUrl = computed(() => issueFormUrl('chapter-verification', { title: `[Verify] ${issueTitle.value}`, ...chapterParam.value }))
const errataUrl = computed(() => issueFormUrl('errata', { title: `[Errata] ${issueTitle.value}`, ...chapterParam.value }))

const chapterQuizzes = computed(() => number.value ? getQuizzesByChapter(props.book, number.value) : [])
const chapterExercises = computed(() => number.value ? getExercisesByChapter(props.book, number.value) : [])

const { isChapterComplete, markChapterComplete, recordQuizAnswer } = useProgress()
const isComplete = computed(() => number.value ? isChapterComplete(props.book, number.value) : false)

function handleMarkComplete() {
  if (number.value) markChapterComplete(props.book, number.value)
}

function handleQuizAnswer(questionId: string, _selected: number | boolean, isCorrect: boolean) {
  recordQuizAnswer(questionId, isCorrect)
}

const showQuizzes = ref(false)
const showExercises = ref(false)

useHead({
  title: () => chapter.value?.title ? `${chapter.value.title} | Governed by Design` : 'Governed by Design',
})
</script>

<template>
  <div class="bg-paper">
    <article v-if="chapter" class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <nav class="flex flex-wrap items-center gap-2 text-sm text-gray-500 mb-8" aria-label="Breadcrumb">
        <NuxtLink to="/" class="hover:text-ink">Home</NuxtLink>
        <span>/</span>
        <NuxtLink :to="info.path" class="hover:text-ink">{{ info.title }}</NuxtLink>
        <span>/</span>
        <span class="text-ink-900">{{ chapter.title }}</span>
      </nav>

      <header class="mb-8">
        <div class="flex flex-wrap items-center gap-3 mb-4">
          <span class="book-badge" :class="`book-badge-${book}`">{{ info.title }}</span>
          <span v-if="id" class="text-sm text-gray-500">Chapter {{ id }}</span>
          <span v-if="chapter.readingTime" class="text-sm text-gray-500">&middot; {{ chapter.readingTime }} min read</span>
          <span v-if="isComplete" class="ml-auto text-sm text-emerald-700 flex items-center gap-1">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
              <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
            </svg>
            Read
          </span>
        </div>
        <h1 class="text-4xl md:text-5xl font-semibold mb-4 text-balance">
          {{ chapter.title }}
        </h1>
        <div class="rule-gold" />
      </header>

      <VerificationPanel :chapter-id="id" :verify-url="verifyUrl" :errata-url="errataUrl" class="mb-10" />

      <div class="prose prose-lg max-w-none">
        <ContentRenderer :value="chapter" />
      </div>

      <ChapterExercises :chapter-id="id" :book="book" />

      <div class="mt-12 grid gap-4 sm:grid-cols-2">
        <div class="card p-5">
          <h2 class="font-serif text-xl mb-1">Spotted a problem?</h2>
          <p class="text-sm text-gray-600 mb-3">
            Errors, out-of-date references and unclear passages are all worth reporting.
          </p>
          <div class="flex flex-wrap gap-2">
            <a :href="errataUrl" target="_blank" rel="noopener" class="btn-primary">Report an error</a>
            <a :href="verifyUrl" target="_blank" rel="noopener" class="btn-outline">Verify this chapter</a>
          </div>
        </div>
        <div v-if="!isComplete && number" class="card p-5">
          <h2 class="font-serif text-xl mb-1">Finished reading?</h2>
          <p class="text-sm text-gray-600 mb-3">Mark this chapter as read. Progress is stored only in this browser.</p>
          <button class="btn-primary" @click="handleMarkComplete">Mark as read</button>
        </div>
      </div>

      <ChapterTools :chapter-id="id" />

      <section v-if="chapterQuizzes.length > 0" class="mt-12">
        <button
          class="flex items-center justify-between w-full p-4 card hover:border-gold transition-colors"
          :aria-expanded="showQuizzes"
          @click="showQuizzes = !showQuizzes"
        >
          <div class="text-left">
            <h2 class="font-serif text-xl">Check your understanding</h2>
            <p class="text-sm text-gray-500">{{ chapterQuizzes.length }} question{{ chapterQuizzes.length > 1 ? 's' : '' }} on this chapter</p>
          </div>
          <svg :class="['w-5 h-5 text-gray-400 transition-transform', showQuizzes ? 'rotate-180' : '']" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        <div v-if="showQuizzes" class="mt-4 space-y-4">
          <Quiz v-for="quiz in chapterQuizzes" :key="quiz.id" :question="quiz" @answer="handleQuizAnswer" />
        </div>
      </section>

      <section v-if="chapterExercises.length > 0" class="mt-6">
        <button
          type="button"
          class="flex items-center justify-between w-full p-4 card hover:border-gold transition-colors"
          :aria-expanded="showExercises"
          @click="showExercises = !showExercises"
        >
          <div class="text-left">
            <h2 class="font-serif text-xl">Worksheets</h2>
            <p class="text-sm text-gray-500">{{ chapterExercises.length }} interactive worksheet{{ chapterExercises.length > 1 ? 's' : '' }} for this chapter</p>
          </div>
          <svg :class="['w-5 h-5 text-gray-400 transition-transform', showExercises ? 'rotate-180' : '']" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        <div v-if="showExercises" class="mt-4 space-y-6">
          <Exercise v-for="exercise in chapterExercises" :key="exercise.id" :exercise="exercise" />
        </div>
      </section>

      <nav class="chapter-nav" aria-label="Chapter navigation">
        <NuxtLink v-if="prevChapter" :to="prevChapter.path" class="chapter-nav-link">
          <svg class="w-5 h-5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
          </svg>
          <div class="text-left">
            <div class="text-xs text-gray-500">Previous</div>
            <div class="font-medium">{{ prevChapter.title }}</div>
          </div>
        </NuxtLink>
        <div v-else />
        <NuxtLink v-if="nextChapter" :to="nextChapter.path" class="chapter-nav-link text-right">
          <div>
            <div class="text-xs text-gray-500">Next</div>
            <div class="font-medium">{{ nextChapter.title }}</div>
          </div>
          <svg class="w-5 h-5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
          </svg>
        </NuxtLink>
        <div v-else />
      </nav>
    </article>

    <div v-else class="max-w-4xl mx-auto px-4 py-16 text-center">
      <p class="text-gray-600">Chapter not found.</p>
      <NuxtLink :to="info.path" class="text-ink underline mt-4 inline-block">Back to {{ info.title }}</NuxtLink>
    </div>
  </div>
</template>
