<script lang="ts">
  import type { MasterySchemaWithConfig, MasteryConfigLevel } from '../types/models'

  // Shows how many of the given mastery values fall into each level of the mastery schema
  let {
    values,
    masterySchema,
  }: {
    values: number[]
    masterySchema: MasterySchemaWithConfig | null | undefined
  } = $props()

  const segments = $derived.by(() => {
    const levels: MasteryConfigLevel[] = masterySchema?.config?.levels || []
    return levels
      .map(level => ({
        level,
        count: values.filter(v => v >= level.minValue && v <= level.maxValue).length,
      }))
      .filter(segment => segment.count > 0)
  })
  const total = $derived(segments.reduce((sum, segment) => sum + segment.count, 0))
  const description = $derived(
    segments.map(segment => `${segment.level.title}: ${segment.count}`).join(', ')
  )
</script>

<div
  class="distribution-bar"
  role="img"
  aria-label={total ? `Fordeling: ${description}` : 'Ingen observasjoner ennå'}
  title={total ? description : 'Ingen observasjoner ennå'}
>
  {#each segments as segment (segment.level.title)}
    <span style="flex: {segment.count} 1 0; background: {segment.level.color}"></span>
  {/each}
</div>

<style>
  .distribution-bar {
    display: flex;
    height: 8px;
    min-width: 5rem;
    background: var(--bs-gray-200, #e9ecef);
  }
  .distribution-bar span {
    display: block;
  }
</style>
