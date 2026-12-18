<script lang="ts">
  import type { ObservationType } from '../../generated/types.gen'

  import { useMasteryCalculations } from '../../utils/masteryHelpers'
  import { getContrastFriendlyTextColor } from '../../utils/functions'
  import type { MasterySchemaWithConfig } from '../../types/models'
  import ObservationMarkers from './ObservationMarkers.svelte'

  let {
    masterySchema,
    masteryValue = $bindable(),
    label = 'Mastery Value',
    isInputEnabled = true,
    observations = [],
  }: {
    masterySchema: MasterySchemaWithConfig
    masteryValue: number
    label?: string
    isInputEnabled?: boolean
    observations?: ObservationType[]
  } = $props()

  const {
    minValue,
    maxValue,
    inputValueIncrement,
    masteryLevels,
    hasLevels,
    defaultValue,
    calculateValuePosition,
    calculateRungWidth,
    calculateSafeMasteryValue,
  } = $derived(useMasteryCalculations(masterySchema))

  const thumbWidth = 40
  const arrowHeadWidth = 40
  let inputContainerWidth = $state(0)

  const calculateThumbCenter = (value: number) =>
    (inputContainerWidth * calculateValuePosition(value)) / 100

  const thumbXPosition = $derived(calculateValuePosition(masteryValue))
  const thumbCenterX = $derived(calculateThumbCenter(masteryValue))

  const safeMasteryValue = $derived(calculateSafeMasteryValue(masteryValue))

  const gapColor = $derived(masteryLevels[0].color)
  const indicatorColor = $derived(masteryLevels[masteryLevels.length - 1].color)
  const stripeWidth = $derived(calculateValuePosition(masteryValue) / 10)

  const marginTop = $derived(masterySchema?.config?.isMasteryValueVisible ? '5' : '3')

  const isSliderVisible = $derived(
    !!masterySchema?.config?.isMasteryValueInputEnabled && isInputEnabled
  )

  // Set default value when masteryValue is null/undefined and schema is available
  $effect(() => {
    if ((masteryValue === null || masteryValue === undefined) && hasLevels) {
      masteryValue = defaultValue
    }
  })
</script>

{#snippet incrementIndicatorShape(faded: boolean)}
  <div
    class="increment-indicator-shape hatched-background"
    class:increment-indicator-faded={faded}
  ></div>
{/snippet}

<div class="d-flex flex-column h-100">
{#if label}
  <label class="form-label" for="mastery-slider">
    {label}
  </label>
{/if}

<div
  class="stairs-container d-flex align-items-end flex-grow-1"
  bind:clientWidth={inputContainerWidth}
>
  {#each masteryLevels as masteryLevel, index}
    <span
      class="rung flex-grow d-flex align-items-end {index === 0
        ? 'justify-content-start text-start'
        : index === masteryLevels.length - 1
          ? 'justify-content-end text-end'
          : 'justify-content-center text-center'}"
      style="width: {calculateRungWidth(index)}%;"
    >
      <span class="lh-sm mastery-level-title">
        {masteryLevel.title}
      </span>
    </span>
  {/each}
  {#if masterySchema?.config?.isIncrementIndicatorEnabled}
    <!-- horizontal arrow visualizing mastery position -->
    <div
      id="increment-indicator"
      title={`${safeMasteryValue}`}
      style="--thumb-position: {thumbCenterX}px; --arrow-head-width: {arrowHeadWidth}px; --indicator-color: {indicatorColor}; --gap-color: {gapColor}; --stripe-width: {stripeWidth};"
    >
      {@render incrementIndicatorShape(true)}
      <div class="increment-indicator-clip">
        {@render incrementIndicatorShape(false)}
      </div>
    </div>
    <ObservationMarkers {observations} calculatePosition={calculateThumbCenter} inset="0 -1px" />
  {/if}

  {#if masterySchema?.config?.isMasteryValueVisible}
    <!-- mastery value number -->
    <div id="value-indicator" style="left: {thumbCenterX}px;">
      {safeMasteryValue}
    </div>
  {/if}
</div>

{#if isSliderVisible}
  <div class="input-container d-flex align-items-end mt-{marginTop} mb-4">
    <!-- slider input -->
    <input
      id="mastery-slider"
      type="range"
      min={minValue}
      max={maxValue}
      step={inputValueIncrement}
      class="slider"
      style="--thumb-width: {thumbWidth}px; --thumb-overhang: {thumbWidth / 2}px;"
      bind:value={masteryValue}
    />
  </div>
{/if}
</div>

<style>
  label {
    font-weight: 600;
  }

  .stairs-container {
    position: relative;
    min-height: 0;
    width: 100%;
  }

  .input-container {
    position: relative;
    height: 20px;
    width: 100%;
  }

  .mastery-level-title {
    font-weight: 600;
    z-index: 1;
    padding: 0 0.3rem;
    background-color: rgba(255, 255, 255, 0.6);
  }

  #increment-indicator {
    position: absolute;
    left: 0px;
    top: 50%;
    transform: translateY(-50%);
    width: 100%;
    height: 40px;
    pointer-events: none;
    filter: drop-shadow(1px 0 0 var(--indicator-color)) drop-shadow(-1px 0 0 var(--indicator-color))
      drop-shadow(0 1px 0 var(--indicator-color)) drop-shadow(0 -1px 0 var(--indicator-color));
  }

  .increment-indicator-shape {
    position: absolute;
    left: 0;
    top: 0;
    width: clamp(0px, var(--thumb-position), 100%);
    height: 40px;
    clip-path: polygon(
      0 10px,
      calc(100% - var(--arrow-head-width)) 10px,
      calc(100% - var(--arrow-head-width)) 0,
      100% 50%,
      calc(100% - var(--arrow-head-width)) 100%,
      calc(100% - var(--arrow-head-width)) 30px,
      0 30px
    );
  }

  .increment-indicator-clip {
    position: absolute;
    inset: 0;
    overflow: hidden;
  }

  .increment-indicator-faded {
    opacity: 0.1;
    filter: drop-shadow(1px 0 0 var(--indicator-color)) drop-shadow(-1px 0 0 var(--indicator-color))
      drop-shadow(0 1px 0 var(--indicator-color)) drop-shadow(0 -1px 0 var(--indicator-color));
  }

  .hatched-background {
    background: repeating-linear-gradient(
      120deg,
      var(--indicator-color),
      var(--indicator-color) calc(var(--stripe-width) * 1px),
      var(--gap-color) calc(var(--stripe-width) * 1px),
      var(--gap-color) 10px
    );
  }

  #value-indicator {
    position: absolute;
    top: 10%;
    left: 0;
    text-align: center;
    width: auto;
    padding: 0.6rem 0.75rem;
    background-color: rgba(255, 255, 255, 0.6);
    border-radius: 50%;
    transform: translateX(-50%);
  }

  .rung {
    font-size: medium;
    height: 100%;
    background-color: white;
  }

  .rung span {
    font-size: 1.5rem;
    font-weight: 600;
  }

  .slider {
    width: calc(100% + var(--thumb-width));
    margin-left: calc(0px - var(--thumb-overhang));
    flex-shrink: 0;
    height: 10px;
    padding: 0;
    background: linear-gradient(
      to right,
      transparent var(--thumb-overhang),
      var(--bs-gray) var(--thumb-overhang),
      var(--bs-gray) calc(100% - var(--thumb-overhang)),
      transparent calc(100% - var(--thumb-overhang))
    );
    box-sizing: border-box;
    -webkit-appearance: none;
    appearance: none;
    outline: none;
  }

  .slider::-webkit-slider-runnable-track {
    width: 100%;
    height: 10px;
  }

  .slider::-moz-range-track {
    width: 100%;
    height: 10px;
  }

  .slider::-webkit-slider-thumb {
    /* Override default look */
    -webkit-appearance: none;
    width: var(--thumb-width);
    height: 50px;
    border-radius: 3px;
    appearance: none;
    box-sizing: border-box;
    border: 1px solid var(--pkt-color-grays-gray-500);
    cursor: pointer;
    background-color: var(--pkt-color-grays-gray-100);
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
  }

  .slider::-moz-range-thumb {
    width: var(--thumb-width);
    height: 50px;
    border-radius: 3px;
    box-sizing: border-box;
    border: 1px solid var(--pkt-color-grays-gray-500);
    cursor: pointer;
    background-color: var(--pkt-color-grays-gray-100);
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
  }
</style>
