<script lang="ts">
  import type { Snippet } from 'svelte'
  import type { ObservationType, GoalType, UserType, SubjectType } from '../generated/types.gen'
  import type { MasterySchemaWithConfig, ObservationWithTagsArray } from '../types/models'
  import { isNumber } from '../utils/functions'

  import AuthorInfo from './AuthorInfo.svelte'
  import ObservationWidgets from './edit/ObservationWidgets.svelte'
  import ObservationVisibilityMarker from './ObservationVisibilityMarker.svelte'
  import Tags from './Tags.svelte'
  import MasteryValueInput from './MasteryValueInput.svelte'

  const {
    observation,
    masterySchema,
    goal,
    student,
    subject,
    onRefresh = () => {},
    onDelete = () => {},
    widgets = ['view', 'delete', 'update', 'productUrl'],
    header,
  }: {
    observation: ObservationWithTagsArray
    masterySchema?: MasterySchemaWithConfig
    goal?: GoalType
    student?: UserType
    subject?: SubjectType
    onRefresh?: Function
    onDelete?: Function
    widgets?: Array<'update' | 'delete' | 'view' | 'productUrl'>
    header?: Snippet
  } = $props()

  const hasMasteryValue = $derived(!!masterySchema && isNumber(observation.masteryValue))

  const hasTags = $derived(!!observation.tags?.length)

  const hasAnyObservationData = $derived(
    hasMasteryValue || observation.masteryDescription || observation.feedforward || hasTags
  )
</script>

<div class="observation-card">
  {#if hasAnyObservationData}
    <div class="observation-mastery-panel">
      <!-- Description -->
      {#if observation.masteryDescription}
        <span class="mastery-text">
          <span class="mastery-icon">←</span>
          {observation.masteryDescription}
        </span>
        {#if observation.feedforward || hasMasteryValue || observation.tags}
          <!-- Add divider if there's more -->
          <hr class="divider" />
        {/if}
      {/if}

      <!-- Feedforward -->
      {#if observation.feedforward}
        <div class="mastery-text">
          <span class="mastery-icon">→</span>
          {observation.feedforward}
        </div>
        {#if hasMasteryValue || observation.tags}
          <!-- Add divider if there's more -->
          <hr class="divider" />
        {/if}
      {/if}

      <!-- Mastery Value -->
      {#if hasMasteryValue}
        <div class="mastery-value-container">
          <MasteryValueInput
            {masterySchema}
            value={observation.masteryValue as number}
            isInputEnabled={false}
          />
        </div>
        {#if hasTags}
          <!-- Add divider if there's more -->
          <hr class="divider" />
        {/if}
      {/if}

      <!-- Tags -->
      {#if hasTags}
        <div class="observation-tags">
          <Tags tags={observation.tags as string[]} />
        </div>
      {/if}
    </div>
  {:else}
    <!-- Nothing much to see here -->
    <span class="mastery-empty">–</span>
  {/if}

  <div class="observation-meta">
    {@render header?.()}
    <div class="observation-author">
      <ObservationVisibilityMarker {observation} />
      <AuthorInfo item={observation} />
    </div>
  </div>

  {#if goal && student && subject}
    <div class="observation-widgets">
      <ObservationWidgets
        {observation}
        {goal}
        {student}
        {subject}
        {widgets}
        {onRefresh}
        {onDelete}
      />
    </div>
  {/if}
</div>

<style>
  .mastery-value-container {
    height: 5rem;
    width: 100%;
  }

  .observation-card {
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
  }

  .observation-meta {
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }

  .observation-meta :global(pkt-tag) {
    display: inline-flex;
    align-items: center;
  }

  .observation-author {
    font-size: 0.9rem;
    color: #999;
  }

  .observation-mastery-panel {
    container-type: inline-size;
    position: relative;
    padding: 1rem 0.75rem;
    line-height: 1.45;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 0.5rem;
    min-height: 3.5rem;
    border: 1px solid var(--bs-gray);
  }

  .mastery-text {
    display: flex;
    font-weight: 500;
    gap: 0.5rem;
    font-style: italic;
    opacity: 0.85;
    overflow-wrap: break-word;
  }

  .divider {
    opacity: 0.5;
    border-top: 1px solid var(--bs-gray);
    margin: 0.5rem 0;
  }

  .mastery-icon {
    flex-shrink: 0;
    font-style: normal;
    font-weight: 700;
  }

  .mastery-empty {
    opacity: 0.35;
    margin: auto;
  }
</style>
