<script lang="ts">
  import { useMasteryCalculations } from '../../utils/masteryHelpers'
  import type { MasterySchemaWithConfig } from '../../types/models'

  let {
    masterySchema,
    masteryValue = $bindable(),
    label = 'Mastery Value',
    isInputEnabled = true,
  }: {
    masterySchema: MasterySchemaWithConfig
    masteryValue: number
    label?: string
    isInputEnabled?: boolean
  } = $props()

  let hoveredValue = $state<number | null>(null)

  // Random name to ensure multiple instances of this component can coexist
  const inputName = `stars-${Math.random().toString(36).slice(2)}`

  const { masteryLevels, hasLevels, defaultValue } = $derived(useMasteryCalculations(masterySchema))

  const isValueHighlighted = (value: number): boolean => {
    const targetValue = hoveredValue ?? masteryValue
    return targetValue !== null && value <= targetValue
  }

  const handleStarClick = (value: number) => {
    if (isInputEnabled && masterySchema?.config?.isMasteryValueInputEnabled) {
      masteryValue = value
    }
  }

  // Set default value when masteryValue is null/undefined and schema is available
  $effect(() => {
    if ((masteryValue === null || masteryValue === undefined) && hasLevels) {
      masteryValue = defaultValue
    }
  })
</script>

<div class="container">
  {#if label}
    <label class="form-label" for="mastery-slider">
      {label}
    </label>
  {/if}

  <div class="stars-container">
    {#each masteryLevels as masteryLevel, index}
      <label
        title="{index + 1} stjerne{index === 0 ? '' : 'r'}"
        class:highlighted={isValueHighlighted(masteryLevel.minValue)}
        style="--star-color: {masteryLevel.color}"
        onmouseenter={() => (hoveredValue = masteryLevel.minValue)}
        onmouseleave={() => (hoveredValue = null)}
      >
        <input
          id="{inputName}-{masteryLevel.minValue}"
          name={inputName}
          class:cursor-pointer={isInputEnabled}
          type="radio"
          value={masteryLevel.minValue}
          bind:group={masteryValue}
          disabled={!isInputEnabled || !masterySchema?.config?.isMasteryValueInputEnabled}
          onchange={() => handleStarClick(masteryLevel.minValue)}
        />
        <svg viewBox="0 0 576 512" height="2em" xmlns="http://www.w3.org/2000/svg">
          <path
            d="M316.9 18C311.6 7 300.4 0 288.1 0s-23.4 7-28.8 18L195 150.3 51.4 171.5c-12 1.8-22 10.2-25.7 21.7s-.7 24.2 7.9 32.7L137.8 329 113.2 474.7c-2 12 3 24.2 12.9 31.3s23 8 33.8 2.3l128.3-68.5 128.3 68.5c10.8 5.7 23.9 4.9 33.8-2.3s14.9-19.3 12.9-31.3L438.5 329 542.7 225.9c8.6-8.5 11.7-21.2 7.9-32.7s-13.7-19.9-25.7-21.7L381.2 150.3 316.9 18z"
          ></path>
        </svg>
      </label>
    {/each}
  </div>
</div>

<style>
  .form-label {
    font-weight: 600;
  }

  .container {
    display: flex;
    flex-direction: column;
    position: relative;
    height: 100%;
    padding: 0px;
  }

  .stars-container {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 1rem;
  }

  .stars-container input {
    position: absolute;
    appearance: none;
  }

  .stars-container label {
    font-size: 30px;
    position: relative;
    display: inline-block;
    transition: transform 0.3s ease;
  }

  .cursor-pointer {
    cursor: pointer;
  }

  .stars-container label svg {
    fill: #666;
    transition: fill 0.3s ease;
  }

  .stars-container label::before,
  .stars-container label::after {
    content: '';
    position: absolute;
    width: 6px;
    height: 6px;
    background-color: var(--star-color);
    border-radius: 50%;
    opacity: 0;
    transform: scale(0);
    transition:
      transform 0.4s ease,
      opacity 0.4s ease;
  }

  .stars-container label::before {
    top: -15px;
    left: 50%;
    transform: translateX(-50%) scale(0);
  }

  .stars-container label::after {
    bottom: -15px;
    left: 50%;
    transform: translateX(-50%) scale(0);
  }

  .stars-container label:hover::before,
  .stars-container label:hover::after {
    opacity: 1;
    transform: translateX(-50%) scale(1.5);
  }

  .stars-container label:hover {
    transform: scale(1.2);
    animation: pulse 0.6s infinite alternate;
  }

  /* Apply highlighted styles when star should be filled */
  .stars-container label.highlighted svg {
    fill: var(--star-color);
    filter: drop-shadow(0 0 15px var(--star-color));
    animation: shimmer 1s ease infinite alternate;
  }

  /* Extra emphasis on hover */
  .stars-container label:hover.highlighted svg {
    animation: pulse 0.8s infinite alternate;
  }

  @keyframes pulse {
    0% {
      transform: scale(1);
    }
    100% {
      transform: scale(1.1);
    }
  }

  @keyframes shimmer {
    0% {
      filter: drop-shadow(0 0 10px color-mix(in srgb, var(--star-color) 50%, transparent));
    }
    100% {
      filter: drop-shadow(0 0 20px var(--star-color));
    }
  }
</style>
