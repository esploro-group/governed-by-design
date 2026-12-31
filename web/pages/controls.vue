<script setup lang="ts">
const { controls, objectives } = useControls()
const { chapters } = useTools()

// Group by chapter, then by the chapter section (the control layer), in book order.
const groups = computed(() => {
  const out: { chapter: string, sections: { title: string, controls: Control[] }[] }[] = []
  for (const c of controls) {
    let g = out.find(x => x.chapter === c.chapter)
    if (!g) out.push(g = { chapter: c.chapter, sections: [] })
    let s = g.sections.find(x => x.title === c.section)
    if (!s) g.sections.push(s = { title: c.section, controls: [] })
    s.controls.push(c)
  }
  return out
})

useHead({ title: 'Controls | Governed by Design' })
</script>

<template>
  <div>
    <section class="bg-ink text-white py-14">
      <div class="container-page">
        <p class="eyebrow text-gold-300 mb-3">Control catalogue</p>
        <h1 class="text-4xl md:text-5xl font-semibold text-white mb-4">Controls</h1>
        <p class="text-ink-100 max-w-3xl">
          Every control the books specify has a stable id. Cite it in code, test names, policy files and
          evidence packs to say which control a check implements. An id does not change when the text is
          revised; each one links to its section.
        </p>
        <p class="text-ink-100 max-w-3xl mt-3">
          The same catalogue is published as data in
          <a :href="repoFileUrl('controls/uk.yml')" target="_blank" rel="noopener" class="underline">controls/uk.yml</a>,
          generated from the chapters.
        </p>
      </div>
    </section>

    <section class="py-10">
      <div class="container-page">
        <div v-for="g in groups" :key="g.chapter" class="mb-10">
          <h2 class="text-2xl mb-4">
            <NuxtLink :to="chapters[g.chapter]?.path" class="hover:text-gold-600">{{ g.chapter }}<template v-if="chapters[g.chapter]">: {{ chapters[g.chapter].title }}</template></NuxtLink>
          </h2>
          <div v-for="s in g.sections" :key="s.title" class="mb-8">
            <h3 class="font-sans font-semibold text-lg text-ink-900 mb-3">{{ s.title }}</h3>
            <div class="grid gap-4 md:grid-cols-2">
              <article v-for="c in s.controls" :id="c.id" :key="c.id" class="card p-5 flex flex-col gap-2 scroll-mt-24">
                <p class="font-mono text-sm">
                  <NuxtLink :to="c.web" class="text-ink-900 underline decoration-gold/50 underline-offset-2 hover:text-gold-600">{{ c.id }}</NuxtLink>
                </p>
                <h4 class="font-sans font-semibold text-ink-900">{{ c.title }}</h4>
                <p class="text-sm text-gray-700">{{ c.statement }}</p>
                <p class="text-xs text-gray-600">
                  <span class="font-medium">Objective:</span> {{ objectives[c.objective] ?? c.objective }}
                </p>
              </article>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
