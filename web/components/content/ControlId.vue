<script setup lang="ts">
// Printed under a control's heading in a chapter (from \controlid in the LaTeX).
// The element's id is the control id, so links to /<book>/<chapter>#<id> land here.
const props = defineProps<{ control: string, objective?: string }>()
const { objectives } = useControls()
const objectiveLabel = computed(() => (props.objective && objectives[props.objective]) || props.objective)
</script>

<template>
  <p :id="control" class="not-prose control-id text-sm text-gray-600 -mt-2 mb-4 scroll-mt-24">
    <span class="font-medium text-ink-900">Control id:</span>{{ " " }}
    <a :href="`#${control}`" class="font-mono text-ink-900 underline decoration-gold/50 underline-offset-2 hover:text-gold-600">{{ control }}</a>
    <template v-if="objectiveLabel">
      &middot; <NuxtLink to="/controls" class="hover:underline">{{ objectiveLabel }}</NuxtLink>
    </template>
  </p>
</template>
