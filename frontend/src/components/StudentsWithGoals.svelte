<script lang="ts">
  import type {
    GoalType,
    UserType,
    SubjectType,
    ObservationType,
    GroupType,
  } from '../generated/types.gen'
  import type { GoalDecorated } from '../types/models'

  import { dataStore } from '../stores/data'
  import { MISSING_REASON_NO_OBSERVATIONS } from '../utils/constants'
  import { localStorage } from '../stores/localStorage'
  import { t } from '../stores/translations'
  import {
    staleObservationDays,
    DEFAULT_STALE_OBSERVATION_DAYS,
  } from '../stores/localStorageFunctions'
  import {
    lastObservedAt,
    daysSince,
    staleSkin,
    staleSortValue,
    daysSinceLabel,
  } from '../utils/lastObserved'

  import '@oslokommune/punkt-elements/dist/pkt-tag.js'
  import MasteryLevelBadge from './MasteryLevelBadge.svelte'
  import MasteryBarChart from './MasteryBarChart.svelte'
  import MasteryDistributionBar from './MasteryDistributionBar.svelte'
  import Statuses from './Statuses.svelte'
  import UserNameLink from './UserNameLink.svelte'
  import StudentSubjectChart from './StudentSubjectChart.svelte'
  import ObservationWidgets from './edit/ObservationWidgets.svelte'
  import StatusWidgets from './edit/StatusWidgets.svelte'

  let {
    students,
    goals,
    goalsWithMasteryByStudentId,
    subject,
    statusesKey = 0,
    onRefreshRequired,
  }: {
    group: GroupType
    students: UserType[]
    goals: GoalType[]
    goalsWithMasteryByStudentId: Record<string, GoalDecorated[]>
    subject: SubjectType
    statusesKey?: number
    onRefreshRequired: () => void
  } = $props()

  const isSubjectPolarChartVisible = localStorage<boolean>('isSubjectPolarChartVisible')

  // Sort state
  type SortKey = 'name' | string // 'name' or goalId
  let sortBy = $state<SortKey>('name')
  let sortDirection = $state<'asc' | 'desc'>('asc')

  // Top scrollbar mirror
  let gridElement = $state<HTMLDivElement | null>(null)
  let topScrollElement = $state<HTMLDivElement | null>(null)
  let gridScrollWidth = $state(0)

  // Compute grid template columns based on which features are enabled
  const gridTemplateColumns = $derived.by(() => {
    const nameCol = 'max-content'
    const normalCol = 'minmax(7rem, auto)'
    const statusCol = 'max-content'
    const cols: string[] = [nameCol]
    if ($isSubjectPolarChartVisible) {
      cols.push('7rem') // polar chart column stays fixed
    }
    goals.forEach(() => cols.push(normalCol)) // one column per goal
    if ($dataStore.currentSchool?.isStatusEnabled && subject) {
      cols.push(statusCol) // status column needs more space
    }
    return cols.join(' ')
  })

  // Compute observation count per student per goal
  let observationCountByStudentAndGoal = $derived.by(() => {
    const counts: Record<string, Record<string, number>> = {}
    Object.entries(goalsWithMasteryByStudentId).forEach(([studentId, decoratedGoals]) => {
      counts[studentId] = {}
      decoratedGoals.forEach(goal => {
        counts[studentId][goal.id] = goal.observations?.length || 0
      })
    })
    return counts
  })

  // Days since the latest observation in this subject, per student (null = never observed)
  const staleLimitDays = $derived($staleObservationDays || DEFAULT_STALE_OBSERVATION_DAYS)
  const daysSinceLastObservationByStudentId = $derived.by(() => {
    const result: Record<string, number | null> = {}
    students.forEach(student => {
      const observations = (goalsWithMasteryByStudentId[student.id] || []).flatMap(
        goal => goal.observations || []
      )
      result[student.id] = daysSince(lastObservedAt(observations))
    })
    return result
  })

  // Sorted students list
  let sortedStudents = $derived.by(() => {
    const sorted = [...students]
    sorted.sort((a, b) => {
      let comparison: number
      if (sortBy === 'name') {
        comparison = a.name.localeCompare(b.name, 'no')
      } else if (sortBy === 'lastObserved') {
        comparison =
          staleSortValue(daysSinceLastObservationByStudentId[a.id] ?? null) -
          staleSortValue(daysSinceLastObservationByStudentId[b.id] ?? null)
      } else {
        // sortBy contains a goalId when not sorting by name
        const goalId = sortBy
        const countA = observationCountByStudentAndGoal[a.id]?.[goalId] ?? 0
        const countB = observationCountByStudentAndGoal[b.id]?.[goalId] ?? 0
        comparison = countA - countB
      }
      return sortDirection === 'asc' ? comparison : -comparison
    })
    return sorted
  })

  const handleHeaderClick = (key: SortKey) => {
    if (sortBy === key) {
      // Toggle direction
      sortDirection = sortDirection === 'asc' ? 'desc' : 'asc'
    } else {
      // New sort key
      sortBy = key
      sortDirection = key === 'name' ? 'asc' : 'desc' // Default: name asc, observations desc, longest since last observation first
    }
  }

  const getSortIndicator = (key: SortKey): string => {
    if (sortBy !== key) return ''
    return sortDirection === 'asc' ? ' ▲' : ' ▼'
  }

  const isMasteryBarChartVisible = localStorage<boolean>('isMasteryBarChartVisible')

  const syncFromGrid = () => {
    if (topScrollElement && gridElement) topScrollElement.scrollLeft = gridElement.scrollLeft
  }

  const syncFromTop = () => {
    if (gridElement && topScrollElement) gridElement.scrollLeft = topScrollElement.scrollLeft
  }

  const getMasterySchemaForGoal = (goal: GoalType) => {
    return $dataStore.masterySchemas.find(ms => ms.id === goal.masterySchemaId)
  }

  const getDecoratedGoalFor = (studentId: string, goalId: string): GoalDecorated | null => {
    const studentGoals = goalsWithMasteryByStudentId[studentId] || []
    return studentGoals.find(goal => goal.id === goalId) || null
  }

  // Latest mastery value per student for a goal, used for the distribution bar in the column header
  const getMasteryValuesForGoal = (goalId: string): number[] =>
    students
      .map(student => getDecoratedGoalFor(student.id, goalId)?.masteryData?.mastery)
      .filter((value): value is number => typeof value === 'number')

  const getObservationValues = (goal: GoalDecorated | null): number[] => {
    if (!goal?.observations) return []
    const observations: ObservationType[] = goal.observations
    return observations.map(o => o.masteryValue).filter((v): v is number => v != null)
  }

  $effect(() => {
    if (!gridElement) return
    sortedStudents // re-observe when rows change
    goals // re-observe when goals change
    const resizeObserver = new ResizeObserver(() => {
      gridScrollWidth = gridElement!.scrollWidth
    })
    resizeObserver.observe(gridElement)
    for (const child of gridElement.children) resizeObserver.observe(child)
    return () => resizeObserver.disconnect()
  })
</script>

<div class="scroll-mirror" bind:this={topScrollElement} onscroll={syncFromTop}>
  <div style="width: {gridScrollWidth}px; height: 1px;"></div>
</div>

<div
  class="students-grid"
  bind:this={gridElement}
  onscroll={syncFromGrid}
  aria-label="Elevliste"
  style="grid-template-columns: {gridTemplateColumns}"
>
  <span class="item header header-row">
    <button
      class="column-header-button sortable"
      onclick={() => handleHeaderClick('name')}
      title="Sorter etter elevnavn"
    >
      Elev{getSortIndicator('name')}
    </button>
    <button
      class="column-header-button sortable ms-3"
      onclick={() => handleHeaderClick('lastObserved')}
      title="Sorter etter hvor lenge siden eleven sist ble observert i dette faget"
    >
      Sist observert{getSortIndicator('lastObserved')}
    </button>
  </span>
  {#if $isSubjectPolarChartVisible}
    <span class="item header header-row">Oversikt</span>
  {/if}
  {#each goals as goal (goal.id)}
    <span class="item header header-row">
      <div class="d-flex flex-column gap-1 w-100">
        <button
          onclick={() => handleHeaderClick(goal.id)}
          class="column-header-button sortable {goal.isRelevant
            ? ''
            : 'hatched-background text-muted'}"
          title="Sorter etter antall {t('observation', { form: 'plu-indef' })} for dette {t(
            'goal',
            {
              form: 'sin-def',
            }
          )}"
        >
          {goal.title || goal.sortOrder}{getSortIndicator(goal.id)}
        </button>
        <MasteryDistributionBar
          values={getMasteryValuesForGoal(goal.id)}
          masterySchema={getMasterySchemaForGoal(goal)}
        />
      </div>
    </span>
  {/each}
  {#if $dataStore.currentSchool.isStatusEnabled && subject}
    <span class="item header header-row">Status</span>
  {/if}

  {#each sortedStudents as student (student.id)}
    {@const daysSinceLast = daysSinceLastObservationByStudentId[student.id] ?? null}
    <span class="item student-name">
      <span class="d-flex flex-column align-items-start gap-1">
        <UserNameLink user={student} />
        <pkt-tag
          skin={staleSkin(daysSinceLast, staleLimitDays)}
          title="Sist observert i dette faget"
        >
          {daysSinceLabel(daysSinceLast)}
        </pkt-tag>
      </span>
    </span>
    {#if $isSubjectPolarChartVisible && student && subject}
      <span class="item centered p-1">
        <div class="chart-wrapper">
          <StudentSubjectChart {student} {subject} />
        </div>
      </span>
    {/if}
    {#each goals as goal (goal.id)}
      {@const decoratedGoal = getDecoratedGoalFor(student.id, goal.id)}
      <span class="item gap-1 goal-cell">
        <MasteryLevelBadge
          masteryData={decoratedGoal.masteryData}
          masterySchema={getMasterySchemaForGoal(goal)}
          dataMissingReason={decoratedGoal.masteryData ? undefined : MISSING_REASON_NO_OBSERVATIONS}
        />
        {#if $isMasteryBarChartVisible}
          <MasteryBarChart
            data={getObservationValues(decoratedGoal)}
            masterySchema={getMasterySchemaForGoal(goal)}
          />
        {/if}
        <span class="add-observation-button">
          <ObservationWidgets
            {goal}
            {student}
            {subject}
            onRefreshRequired={() => onRefreshRequired()}
            widgets={['create']}
          />
        </span>
      </span>
    {/each}
    {#if $dataStore.currentSchool.isStatusEnabled && subject}
      <span class="item centered">
        <div class="status-controls">
          {#key statusesKey}
            <Statuses {student} {subject} />
          {/key}

          <StatusWidgets
            {student}
            {subject}
            onRefreshRequired={() => onRefreshRequired()}
            widgets={['create']}
          />
        </div>
      </span>
    {/if}
  {/each}
</div>

<style>
  .chart-wrapper {
    width: 70px;
    height: 70px;
  }

  .scroll-mirror {
    overflow-x: auto;
    overflow-y: hidden;
  }

  .students-grid {
    display: grid;
    grid-auto-rows: minmax(2rem, 1fr);
    align-items: stretch;
    gap: 0;
    overflow-x: auto;
  }

  .students-grid .item {
    padding: 0rem 0.5rem 0rem 0.5rem;
    min-height: 2rem;
    display: flex;
    align-items: center;
    align-self: stretch;
    justify-content: space-between;
    border-right: 1px solid var(--bs-border-color);
    border-bottom: 1px solid var(--bs-border-color);
    gap: 0.5rem;
  }

  .students-grid .item.header-row {
    padding: 0.3rem;
    background-color: var(--bs-light);
    font-weight: 800;
    font-size: 0.8rem;
    overflow-wrap: break-word;
    justify-content: center;
  }

  .students-grid .item.header {
    border-top: 1px solid var(--bs-border-color);
  }

  .students-grid .item.header:first-child,
  .students-grid .item.student-name {
    justify-content: flex-start;
    border-left: 1px solid var(--bs-border-color);
    position: sticky;
    left: 0;
    z-index: 3;
  }

  .students-grid .item.student-name {
    background-color: var(--bs-body-bg);
    padding: 0.3rem 0.6rem;
  }

  .sortable {
    cursor: pointer;
    border: none;
    background-color: var(--bs-light);
    font-weight: 800;
  }

  .sortable:hover {
    background-color: var(--bs-gray);
  }

  .status-controls {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-left: auto;
  }

  .add-observation-button {
    display: flex;
  }

  .students-grid .item.centered {
    justify-content: center;
  }

  .students-grid .item.centered .status-controls {
    margin-left: 0;
  }

  .students-grid .goal-cell {
    justify-content: center;
  }

  .column-header-button {
    width: 100%;
    padding: 0.1rem 0.2rem 0.1rem 0.2rem;
    background-color: color-mix(
      in srgb,
      var(--pkt-color-surface-strong-light-green) 70%,
      transparent
    );
    border: 1px solid var(--pkt-color-grays-gray-100);
    z-index: 2;
    min-height: 2.8rem;
  }
</style>
