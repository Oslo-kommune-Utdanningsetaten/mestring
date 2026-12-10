<script lang="ts">
  import type { Snippet } from 'svelte'
  import type { ObservationType, GoalType, UserType, SubjectType } from '../generated/types.gen'
  import type { MasterySchemaWithConfig } from '../types/models'
  import { getMasteryLevelColorByValue, getMasteryTitleByValue } from '../utils/masteryHelpers'
  import { isNumber } from '../utils/functions'

  import AuthorInfo from './AuthorInfo.svelte'
  import ObservationWidgets from './edit/ObservationWidgets.svelte'
  import ObservationVisibilityMarker from './ObservationVisibilityMarker.svelte'
  import Tags from './Tags.svelte'

  const {
    observation,
    masterySchema,
    goal,
    student,
    subject,
    onRefreshRequired = () => {},
    widgets = ['view', 'delete', 'update', 'productUrl'],
    header,
  }: {
    observation: ObservationType
    masterySchema?: MasterySchemaWithConfig
    goal?: GoalType
    student?: UserType
    subject?: SubjectType
    onRefreshRequired?: Function
    widgets?: Array<'update' | 'delete' | 'view' | 'productUrl'>
    header?: Snippet
  } = $props()

  const hasMasteryValue = $derived(!!masterySchema && isNumber(observation.masteryValue))
  const masteryColor = $derived(
    hasMasteryValue
      ? getMasteryLevelColorByValue(observation.masteryValue as number, masterySchema!)
      : null
  )
  const masteryTitle = $derived(
    hasMasteryValue
      ? getMasteryTitleByValue(observation.masteryValue as number, masterySchema!)
      : null
  )
  const isMasteryValueVisible = $derived(
    hasMasteryValue && !!masterySchema?.config?.isMasteryValueVisible
  )
  const tags = $derived((observation.tags || []) as string[])
</script>

<div class="observation-card">
    <div class="observation-mastery-panel" style:--mastery-color={masteryColor}>
      {#if observation.masteryDescription || observation.feedforward}
        <!-- Description and/or feedforward -->
        {#if observation.masteryDescription}
          <span class="mastery-text">
            <span class="mastery-icon">←</span>
            {observation.masteryDescription}
          </span>
        {/if}
        {#if observation.masteryDescription && observation.feedforward}
          <hr class="mastery-divider" />
        {/if}
        {#if observation.feedforward}
          <div class="mastery-text">
            <span class="mastery-icon">→</span>
            {observation.feedforward}
          </div>
        {/if}
        {#if hasMasteryValue}
          <span class="mastery-value-corner">
            <span class="mastery-level-title-corner">
              {masteryTitle}
              {#if isMasteryValueVisible}
                ({observation.masteryValue})
              {/if}
            </span>
          </span>
        {/if}
      {:else if hasMasteryValue}
        <!-- Only value -->
        <div class="mastery-only">
          <span class="mastery-level-title-only">{masteryTitle}</span>
          {#if isMasteryValueVisible}
            <span class="mastery-value-only">{observation.masteryValue}</span>
          {/if}
        </div>
      {:else}
        <!-- Nothing much to see here -->
        <span class="mastery-empty">–</span>
      {/if}
    </div>

    {#if tags.length}
      <div class="observation-tags">
        <Tags {tags} />
      </div>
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
          {onRefreshRequired}
          {widgets}
        />
      </div>
    {/if}
</div>

<style>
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
    border-radius: 4px;
    padding: 1rem 0.75rem;
    line-height: 1.45;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 0.5rem;
    min-height: 3.5rem;
    /* Colors are set by --mastery-color custom property */
    --mastery-color: #888;
    color: color-mix(in srgb, var(--mastery-color) 20%, black);
    background: color-mix(in srgb, var(--mastery-color) 12%, white);
  }

  .mastery-value-corner {
    position: absolute;
    top: -0.6rem;
    right: -0.6rem;
    height: 1.6rem;
    display: flex;
    padding: 0.3rem 0.5rem;
    border-radius: 4px;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 0.95rem;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2);
    background: color-mix(in srgb, var(--mastery-color) 12%, white);
    opacity: 0;
    transition: opacity 0.3s ease;
  }

  .observation-mastery-panel:hover .mastery-value-corner {
    opacity: 0.95;
  }

  .mastery-text {
    display: flex;
    font-weight: 500;
    gap: 0.5rem;
    font-style: italic;
    opacity: 0.85;
    overflow-wrap: break-word;
  }

  .mastery-divider {
    opacity: 0.5;
    border-top: 1px solid currentColor;
    margin: 0.5rem;
  }

  .mastery-icon {
    flex-shrink: 0;
    font-style: normal;
    font-weight: 700;
  }

  .mastery-level-title-corner {
    font-size: 0.8rem;
    opacity: 0.85;
    font-weight: 600;
  }

  .mastery-only {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.3rem;
  }

  .mastery-level-title-only {
    font-size: clamp(0.8rem, 8cqi, 2rem);
    font-weight: 900;
    line-height: 1;
  }

  .mastery-value-only {
    font-weight: 600;
    opacity: 0.5;
    line-height: 1;
  }

  .mastery-empty {
    opacity: 0.35;
    margin: auto;
  }
</style>
