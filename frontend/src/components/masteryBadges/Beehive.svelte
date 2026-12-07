<script lang="ts">
  import type { MasteryData, MasterySchemaWithConfig } from '../../types/models'
  import { useMasteryCalculations } from '../../utils/masteryHelpers'
  import { t } from '../../stores/translations'

  const {
    masteryData,
    masterySchema,
    title,
    isLastValueVisible,
    isBadgeEmpty = false,
    isBadgeVoid = false,
  }: {
    masteryData?: MasteryData
    masterySchema?: MasterySchemaWithConfig | null
    title: string
    isLastValueVisible: boolean
    isBadgeEmpty?: boolean
    isBadgeVoid?: boolean
  } = $props()

  const mastery = $derived(masteryData?.mastery ?? 0)
  const trend = $derived(masteryData?.trend ?? 0)
  const calculations = $derived(useMasteryCalculations(masterySchema))

  // Trend
  const isFlat = $derived(Math.abs(trend) <= calculations.flatTrendThreshold)
  const isIncreasing = $derived(trend > calculations.flatTrendThreshold)
  const isDecreasing = $derived(trend < -calculations.flatTrendThreshold)

  // Colors
  const increasingColor = 'var(--bs-success)'
  const flatColor = 'var(--bs-warning)'
  const decreasingColor = 'var(--bs-danger)'
  const trendColor = $derived.by(() => {
    if (isDecreasing) return decreasingColor
    if (isIncreasing) return increasingColor
    return flatColor
  })

  // Dimensions
  const trendBoxSizeX = 26
  const trendBoxSizeY = 30
  const masteryIndicatorHeight = 4
  const masteryIndicatorOutcrop = 2
  const masteryIndicatorWidth = trendBoxSizeX + masteryIndicatorOutcrop * 2

  // Calculate mastery indicator position based on available space
  const indicatorPosition = (masteryValue: number) => {
    const maxY = trendBoxSizeY - masteryIndicatorHeight
    if (masteryValue < calculations.minValue) return 0
    if (masteryValue > calculations.maxValue) return maxY
    return Math.round((masteryValue / calculations.maxValue) * maxY)
  }
</script>

<span class="badge-container d-inline-flex align-items-center" {title}>
  {#if masteryData}
    <span
      class="trend-box"
      style="background-color: {trendColor}; width: {trendBoxSizeX}px; height: {trendBoxSizeY}px;"
    ></span>
    {#if isLastValueVisible}
      <span
        class="mastery-indicator"
        style="bottom: {indicatorPosition(
          mastery
        )}px; border-color: {trendColor}; height: {masteryIndicatorHeight}px; width: {masteryIndicatorWidth}px; left: {-masteryIndicatorOutcrop}px;"
      ></span>
    {/if}
  {:else if isBadgeEmpty}
    <span
      class="trend-box missing-mastery"
      style="width: {trendBoxSizeX + masteryIndicatorOutcrop * 2}px; height: {trendBoxSizeY}px;"
      title="{t('observation', { form: 'plu-indef', capitalize: true })} mangler"
    ></span>
  {:else if isBadgeVoid}
    <span
      class="trend-box missing-mastery void-badge"
      style="width: {trendBoxSizeX + masteryIndicatorOutcrop * 2}px; height: {trendBoxSizeY}px;"
      title="{t('goal', { form: 'sin-indef', capitalize: true })} mangler"
    ></span>
  {/if}
</span>

<style>
  .badge-container {
    position: relative;
    display: inline-block;
    height: 30px;
    margin-right: 5px;
  }

  .trend-box {
    display: inline-block;
    position: relative;
  }

  .mastery-indicator {
    border-width: 1px 1px 1px 1px;
    border-style: solid;
    position: absolute;
    background-color: white;
  }

  .missing-mastery {
    background-color: white;
    border: 1px solid #ccc;
    position: relative;
  }

  .void-badge {
    background: repeating-linear-gradient(
      -45deg,
      color-mix(in srgb, var(--bs-gray) 50%, transparent),
      color-mix(in srgb, var(--bs-gray) 50%, transparent) 1px,
      white 2px,
      white 4px
    );
  }
</style>
