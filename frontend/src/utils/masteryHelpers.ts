import type { MasterySchemaType } from '../generated'
import type { MasterySchemaWithConfig, MasteryConfigLevel } from '../types/models'
import { isNumber } from './functions'
import { VALUE_INPUT_ORIENTATION, VALUE_INPUT_VARIANT } from './constants'

export const isValueInputVertical = (masterySchema?: MasterySchemaWithConfig | null): boolean =>
  !!masterySchema?.config &&
  VALUE_INPUT_ORIENTATION[masterySchema.config.valueInput as VALUE_INPUT_VARIANT] === 'vertical'

export const getMasteryLevelColorByValue = (
  value: number,
  masterySchema: MasterySchemaWithConfig,
  opacity?: number
): string => {
  const masteryLevels = masterySchema.config?.levels || []
  const masteryLevel = masteryLevels.find(
    (ml: MasteryConfigLevel) => ml.minValue <= value && ml.maxValue >= value
  )
  let color = masteryLevel ? masteryLevel.color : `rgba(100, 100, 100)`
  if (!opacity) {
    return color
  }
  const opacityValue = opacity || 1
  // Extract the RGB values and construct a new RGBA string with the provided opacity
  const rgbaMatch = color.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/)
  const hexMatch = color.match(/#([0-9a-fA-F]{6})/)
  if (rgbaMatch) {
    const r = rgbaMatch[1]
    const g = rgbaMatch[2]
    const b = rgbaMatch[3]
    color = `rgba(${r}, ${g}, ${b}, ${opacityValue})`
  } else if (hexMatch) {
    const hex = hexMatch[1]
    const r = parseInt(hex.substring(0, 2), 16)
    const g = parseInt(hex.substring(2, 4), 16)
    const b = parseInt(hex.substring(4, 6), 16)
    color = `rgba(${r}, ${g}, ${b}, ${opacityValue})`
  }
  return color
}

export const getMasteryTitleByValue = (
  value: number | undefined,
  masterySchema: MasterySchemaWithConfig
): string | undefined => {
  if (!isNumber(value)) return undefined
  if (!masterySchema) return undefined
  const masteryLevels = masterySchema.config?.levels || []
  const masteryLevel = masteryLevels.find(
    (ml: MasteryConfigLevel) => ml.minValue <= value && ml.maxValue >= value
  )
  return masteryLevel ? masteryLevel.title : 'tittel manlger'
}

export const areSchemaValuesConsistent = (masterySchemas: MasterySchemaType[]) => {
  let min: number | null = null
  let max: number | null = null
  let result = true
  masterySchemas.forEach((schema, index) => {
    const { minValue, maxValue } = useMasteryCalculations(schema)
    if (index === 0) {
      // first pass
      min = minValue
      max = maxValue
    } else {
      if (minValue !== min || maxValue !== max) {
        result = false
      }
    }
  })
  return result
}

/**
 * Maps a trend magnitude to a normalized [0, 1] fraction used to size trend badges.
 *
 * - Normalizing by deltaValue (the full scale span) makes this range-independent:
 *   the result is "how much of the entire scale was traversed", identical for a
 *   1-5 or a 1-100 schema.
 * - The sqrt curve is concave (diminishing returns): it exaggerates small trends and
 *   saturates toward the max, rather than scaling linearly.
 */
export const calculateTrendFraction = (trend: number, deltaValue: number): number => {
  if (deltaValue <= 0) return 0
  return Math.sqrt(Math.min(Math.abs(trend) / deltaValue, 1))
}

export function useMasteryCalculations(masterySchema: MasterySchemaWithConfig | null) {
  const masteryLevels = masterySchema?.config?.levels || []
  const hasLevels = masteryLevels.length > 0

  const minValue = hasLevels
    ? Math.min(...masteryLevels.map((lev: MasteryConfigLevel) => lev.minValue))
    : 0
  const maxValue = hasLevels
    ? Math.max(...masteryLevels.map((lev: MasteryConfigLevel) => lev.maxValue))
    : 100
  const inputValueIncrement = masterySchema?.config?.inputIncrement || 1
  const defaultValue = Math.floor((minValue + maxValue) / 2)
  const deltaValue = maxValue - minValue
  const flatTrendThreshold = masterySchema?.config?.flatTrendThreshold || 1
  const isMasteryValueVisible = masterySchema?.config?.isMasteryValueVisible ?? false

  // Calculates the position as a percentage of the total range
  const calculateValuePosition = (value: number): number =>
    maxValue === minValue
      ? 0
      : Math.max(0, Math.min(1, (value - minValue) / (maxValue - minValue))) * 100

  const calculateRungWidth = (index: number): number => {
    const currentLevel = masteryLevels[index]
    const valuesCountTotal = maxValue - minValue + 1
    const valuesCountCurrentLevel = currentLevel.maxValue - currentLevel.minValue + 1
    return (valuesCountCurrentLevel / valuesCountTotal) * 100
  }

  const calculateSafeMasteryValue = (value: number | null | undefined): number => {
    let result: number = defaultValue
    if (value !== null && value !== undefined && isNumber(value)) {
      result = value
    }
    return Number(result.toFixed(0))
  }

  return {
    masteryLevels,
    minValue,
    maxValue,
    deltaValue,
    inputValueIncrement,
    defaultValue,
    calculateValuePosition,
    calculateRungWidth,
    calculateSafeMasteryValue,
    flatTrendThreshold,
    hasLevels,
    isMasteryValueVisible,
  }
}
