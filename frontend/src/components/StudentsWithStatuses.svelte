<script lang="ts">
  import '@oslokommune/punkt-elements/dist/pkt-checkbox.js'
  import type { UserType, SubjectType, StatusType, GroupType } from '../generated/types.gen'
  import type { MasteryConfigLevel, MasterySchemaWithConfig } from '../types/models.d.ts'
  import { statusList } from '../generated/sdk.gen'
  import { dataStore, currentUser } from '../stores/data'
  import { getSubjectName } from '../utils/functions'
  import { getPreferredCreatedParams } from '../stores/localStorageFunctions'
  import { useMasteryCalculations, getMasteryTitleByValue } from '../utils/masteryHelpers'
  import { STATUS_CATEGORY_OPTIONS } from '../utils/constants'
  import { t } from '../stores/translations'

  import MasterySchemaLevel from './MasterySchemaLevel.svelte'
  import UserNameLink from './UserNameLink.svelte'
  import GroupTag from './GroupTag.svelte'
  import ButtonMini from './ButtonMini.svelte'

  let {
    students,
    subjects,
    statusCategoryId,
    groups = [],
  }: {
    students: UserType[]
    subjects: SubjectType[]
    statusCategoryId: string
    groups: GroupType[]
  } = $props()

  type DecoratedGroup = GroupType & {
    studentCount: number
    statusCount: number
  }

  // Ignore responses from superseded requests (not $state, so the effect doesn't track it)
  let latestRequestId = 0

  // Sort state
  type SortKey = 'name' | string // 'name' or subjectId
  let sortBy = $state<SortKey>('name')
  let sortDirection = $state<'asc' | 'desc'>('asc')

  // Data per student per subject: flat map keyed by `studentId:subjectId`
  let statusesByStudentIdAndSubjectId = $state.raw<Record<string, StatusType[]>>({})
  let studentCountsByLevel = $state<number[]>([])
  let isLoadingStatuses = $state<boolean>(false)
  let isCompleteGroupsDetailsEnabled = $state<boolean>(false)
  let isIncompleteGroupsDetailsEnabled = $state<boolean>(false)
  let isOnlyRiskySubjectsEnabled = $state<boolean>(false)

  let selectedLevels = $state<number[]>([])
  let isDetailsEnabled = $derived<boolean>(groups.length > 0 || selectedLevels.length > 0)

  // Top scrollbar mirror
  let gridElement = $state<HTMLDivElement | null>(null)
  let topScrollElement = $state<HTMLDivElement | null>(null)
  let gridScrollWidth = $state(0)

  const filteredSubjects = $derived.by(() => {
    if (isOnlyRiskySubjectsEnabled) {
      // filter out subjects where there are no risky statuses
      return subjects.filter(subject =>
        students.some(student => {
          const statuses = statusesByStudentIdAndSubjectId[`${student.id}:${subject.id}`] || []
          return statuses.some(status => status.masteryValue !== maxValue)
        })
      )
    }
    return subjects
  })

  const gridTemplateColumns = $derived(
    ['minmax(12rem, 1.2fr)', ...filteredSubjects.map(() => 'minmax(8rem, 1fr)')].join(' ')
  )

  const category = $derived($dataStore.statusCategories.find(cat => cat.id === statusCategoryId))

  const isCategoryOfRiskType = $derived(category?.name === STATUS_CATEGORY_OPTIONS.AT_RISK)

  const masterySchema = $derived(
    $dataStore.masterySchemas.find(schema => schema.id === category?.masterySchemaId)
  )

  const { maxValue } = $derived(useMasteryCalculations(masterySchema))

  // Sorted students list
  let sortedStudents = $derived.by(() => {
    let result = [...students]
    if (selectedLevels.length > 0) {
      result = result.filter(student =>
        subjects.some(subject => {
          const statuses = statusesByStudentIdAndSubjectId[`${student.id}:${subject.id}`]
          return statuses?.some(status => {
            return selectedLevels.some(
              levelIndex => getValueForIndex(levelIndex) === status?.masteryValue
            )
          })
        })
      )
    }
    result.sort((a, b) => {
      let comparison: number
      if (sortBy === 'name') {
        comparison = a.name.localeCompare(b.name, 'no')
      } else {
        // sortBy contains a subjectId when not sorting by name
        const subjectId = sortBy
        const statusesA = statusesByStudentIdAndSubjectId[`${a.id}:${subjectId}`]
        const statusesB = statusesByStudentIdAndSubjectId[`${b.id}:${subjectId}`]
        const aggregate = sortDirection === 'asc' ? Math.min : Math.max
        const countA = statusesA?.length ? aggregate(...statusesA.map(s => s.masteryValue ?? 0)) : 0
        const countB = statusesB?.length ? aggregate(...statusesB.map(s => s.masteryValue ?? 0)) : 0
        comparison = countA - countB
      }
      return sortDirection === 'asc' ? comparison : -comparison
    })
    return result
  })

  const studentsWithouRiskyStatuses = $derived.by(() => {
    return students.filter(student =>
      subjects.every(subject => {
        const statuses = statusesByStudentIdAndSubjectId[`${student.id}:${subject.id}`] || []
        return (
          statuses.filter(status => status.masteryValue === maxValue).length === statuses.length
        )
      })
    )
  })

  const decoratedGroups: DecoratedGroup[] = $derived.by(() => {
    const subjectIds = subjects.map(aSubject => aSubject.id)

    // Students grouped by their group IDs for faster lookup
    const studentsByGroupId: Record<string, UserType[]> = {}
    students.forEach(student => {
      student.groupIds.forEach(groupId => {
        if (!studentsByGroupId[groupId]) {
          studentsByGroupId[groupId] = []
        }
        studentsByGroupId[groupId].push(student)
      })
    })

    return $currentUser.allGroups
      .filter((aGroup: GroupType) => aGroup.subjectId && aGroup.type === 'teaching')
      .filter((aGroup: GroupType) => subjectIds.includes(aGroup.subjectId as string))
      .map((aGroup: GroupType) => {
        const studentsInGroup = studentsByGroupId[aGroup.id] ?? []
        return {
          ...aGroup,
          studentCount: studentsInGroup.length,
          // Group only counts statuses in its own subject
          statusCount: studentsInGroup.reduce(
            (count, student) =>
              count +
              (statusesByStudentIdAndSubjectId[`${student.id}:${aGroup.subjectId}`]?.length ?? 0),
            0
          ),
        }
      })
  })

  const groupsMissingStatuses = $derived(
    decoratedGroups.filter((aGroup: DecoratedGroup) => aGroup.statusCount < aGroup.studentCount)
  )

  const groupsWithCompleteStatuses = $derived(
    decoratedGroups.filter((aGroup: DecoratedGroup) => aGroup.statusCount >= aGroup.studentCount)
  )

  const getStudentCountWithoutRiskyStatuses = (): number => {
    if (selectedLevels.length > 0) return 0
    return studentsWithouRiskyStatuses.length
  }

  const getValueForIndex = (levelIndex: number): number => {
    return masterySchema.config.levels[levelIndex]?.maxValue
  }

  const fetchAllStudentData = async () => {
    const requestId = ++latestRequestId
    const newData: Record<string, StatusType[]> = {}
    // Initialize empty status arrays for all students + subjects
    students.forEach(student => {
      subjects.forEach(subject => {
        newData[`${student.id}:${subject.id}`] = []
      })
    })

    let query: Record<string, any> & { school: string } = {
      groups: groups ? groups.map(g => g.id).join(',') : undefined,
      school: $dataStore.currentSchool?.id as string,
      category: statusCategoryId,
    }

    if (category.openFrom && category.openTo) {
      // if category has openFrom and openTo, use them to fetch only statues created withing that range
      const createdAfter = category.openFrom.split('T')[0]
      const createdBefore = category.openTo.split('T')[0]
      query = { ...query, createdAfter, createdBefore }
    } else {
      // otherwise, use preferred created params
      query = { ...query, ...getPreferredCreatedParams() }
    }

    isLoadingStatuses = true
    let result: Awaited<ReturnType<typeof statusList>>
    try {
      result = await statusList({ query })
    } finally {
      if (requestId === latestRequestId) isLoadingStatuses = false
    }
    if (requestId !== latestRequestId) return
    const statuses = result.data || []

    // Build data stucture for lookup of statuses by student and subject
    statuses.forEach(status => {
      const { studentId, subjectId } = status
      if (studentId && subjectId) {
        newData[`${studentId}:${subjectId}`]?.push(status)
      }
    })
    statusesByStudentIdAndSubjectId = newData

    // Build student counts by mastery level
    studentCountsByLevel = masterySchema.config.levels.map(
      (level: MasteryConfigLevel) =>
        students.filter(student =>
          subjects.some(subject =>
            newData[`${student.id}:${subject.id}`]?.some(
              status => status.masteryValue === level.maxValue
            )
          )
        ).length
    )
  }

  const handleToggleLevel = (levelIndex: number) => {
    if (selectedLevels.includes(levelIndex)) {
      selectedLevels = selectedLevels.filter(index => index !== levelIndex)
    } else {
      selectedLevels = [...selectedLevels, levelIndex]
    }
  }

  const handleHeaderClick = (key: SortKey) => {
    if (sortBy === key) {
      // Toggle direction
      sortDirection = sortDirection === 'asc' ? 'desc' : 'asc'
    } else {
      // New sort key
      sortBy = key
      sortDirection = key === 'name' ? 'asc' : 'desc' // Default: name asc, observations desc
    }
  }

  const getSortIndicator = (key: SortKey): string => {
    if (sortBy !== key) return ''
    return sortDirection === 'asc' ? ' ▲' : ' ▼'
  }

  const syncFromGrid = () => {
    if (topScrollElement && gridElement) topScrollElement.scrollLeft = gridElement.scrollLeft
  }

  const syncFromTop = () => {
    if (gridElement && topScrollElement) gridElement.scrollLeft = topScrollElement.scrollLeft
  }

  const generateFileName = () => {
    // generate file name with resolution based on timestamp and 1 second resolution
    const timestamp = new Date().toISOString()
    const date = timestamp.split('T')[0]
    const time = timestamp.split('T')[1].split('.')[0].replaceAll(':', '-')
    return `student-data-${date}T${time}.csv`
  }

  const downloadStudentData = () => {
    if (filteredSubjects.length > 0 && sortedStudents.length > 0) {
      let resolvedSchema: MasterySchemaWithConfig | undefined = undefined

      // Wrangle all data into CSV format
      const headerData = ['Navn', ...filteredSubjects.map(subject => getSubjectName(subject))]
      const csvContent = [headerData.join(';')]
      sortedStudents.forEach(student => {
        const rowData = [student.name]
        filteredSubjects.forEach(subject => {
          const statuses = statusesByStudentIdAndSubjectId[`${student.id}:${subject.id}`]
          const status: StatusType | undefined = statuses?.length > 0 ? statuses[0] : undefined
          let value = ''
          if (!resolvedSchema) {
            resolvedSchema = status
              ? $dataStore.masterySchemas.find(s => s.id === status.masterySchemaId)
              : undefined
          }
          value = getMasteryTitleByValue(status?.masteryValue || undefined, resolvedSchema) || ''
          rowData.push(value)
        })
        csvContent.push(rowData.join(';'))
      })

      // Add a UTF-8 BOM so Excel opens it with the correct encoding
      const blob = new Blob(['\uFEFF' + csvContent.join('\n')], { type: 'text/csv;charset=utf-8;' })

      // Create a temporary URL pointing to the data
      const blobUrl = URL.createObjectURL(blob)

      // Create a hidden anchor element to trigger the download
      const link = document.createElement('a')
      link.href = blobUrl
      link.download = generateFileName()
      link.style.display = 'none'

      // Append link to the DOM, programmatically click it, clean up
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(blobUrl)
    } else {
      console.warn('No subjects or students available for download.')
    }
  }

  $effect(() => {
    if (!gridElement) return
    const obs = new ResizeObserver(() => {
      gridScrollWidth = gridElement!.scrollWidth
    })
    obs.observe(gridElement)
    return () => obs.disconnect()
  })

  // Fetch data for all students
  $effect(() => {
    if (students.length > 0) {
      fetchAllStudentData()
    }
  })
</script>

{#if isLoadingStatuses}
  <div class="d-flex align-items-center gap-2 text-secondary small py-2">
    <span
      class="spinner-border spinner-border-sm"
      role="status"
      aria-label="Henter statuser"
    ></span>
    <span>Henter statuser...</span>
  </div>
{/if}

<!-- Filtering by mastery level -->
{#if masterySchema && category && !isLoadingStatuses}
  {@const levels = isCategoryOfRiskType
    ? masterySchema.config.levels.slice(0, -1)
    : masterySchema.config.levels}

  <table class="my-2 table fixed-layout">
    <colgroup>
      <col class="col-checkbox" />
      <col class="col-label" />
      <col />
    </colgroup>
    <thead>
      <tr>
        <th></th>
        <th></th>
        <th></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td></td>
        <th class="table-header">
          Elever {groups.length > 0 ? `i dette utvalget` : 'på hele skolen'}
        </th>
        <td>{sortedStudents.length}</td>
      </tr>
      {#if isCategoryOfRiskType}
        <tr>
          <td></td>
          <th class="table-header">
            Elever {groups.length > 0 ? `i dette utvalget` : 'på hele skolen'} utenfor fare
          </th>
          <td>
            {getStudentCountWithoutRiskyStatuses()} [{Math.round(
              (getStudentCountWithoutRiskyStatuses() / sortedStudents.length) * 100
            )}%]
          </td>
        </tr>
      {/if}
      {#each levels as level, levelIndex}
        <tr>
          <td>
            <pkt-checkbox
              label={''}
              aria-label="Filter for level {level.title}"
              labelPosition="right"
              layout="horizontal"
              checked={selectedLevels.includes(levelIndex)}
              onchange={() => handleToggleLevel(levelIndex)}
            ></pkt-checkbox>
          </td>
          <th class="table-header">Elever med én eller flere {level.title}</th>
          <td>{studentCountsByLevel[levelIndex] ?? 0}</td>
        </tr>
      {/each}

      {#if groups.length !== 1}
        <tr>
          <td></td>
          <th class="table-header">Grupper som har rapportert alle elever</th>
          <td>
            <div class="d-flex flex-wrap gap-1">
              <span class="group-count">
                {groupsWithCompleteStatuses.length}
              </span>
              <ButtonMini
                options={{
                  title: isCompleteGroupsDetailsEnabled ? 'Skjul grupper' : 'Vis grupper',
                  skin: 'secondary',
                  variant: 'label-only',
                  onClick: () => (isCompleteGroupsDetailsEnabled = !isCompleteGroupsDetailsEnabled),
                }}
              >
                {isCompleteGroupsDetailsEnabled ? 'Skjul grupper' : 'Vis grupper'}
              </ButtonMini>
              {#if isCompleteGroupsDetailsEnabled}
                {#each groupsWithCompleteStatuses as group}
                  <GroupTag
                    href="/groups/{group.id}"
                    {group}
                    isGroupNameEnabled={true}
                    isIconEnabled={false}
                  />
                {/each}
              {/if}
            </div>
          </td>
        </tr>
        <tr>
          <td></td>
          <th class="table-header">Grupper som ikke har rapportert alle elever</th>
          <td>
            <div class="d-flex flex-wrap gap-1">
              <span class="group-count">
                {groupsMissingStatuses.length}
              </span>
              <ButtonMini
                options={{
                  title: isIncompleteGroupsDetailsEnabled ? 'Skjul grupper' : 'Vis grupper',
                  skin: 'secondary',
                  variant: 'label-only',
                  onClick: () =>
                    (isIncompleteGroupsDetailsEnabled = !isIncompleteGroupsDetailsEnabled),
                }}
              >
                {isIncompleteGroupsDetailsEnabled ? 'Skjul grupper' : 'Vis grupper'}
              </ButtonMini>
              {#if isIncompleteGroupsDetailsEnabled}
                {#each groupsMissingStatuses as group}
                  <GroupTag
                    href="/groups/{group.id}"
                    {group}
                    isGroupNameEnabled={true}
                    isIconEnabled={false}
                  />
                {/each}
              {/if}
            </div>
          </td>
        </tr>
      {/if}
    </tbody>
  </table>
{/if}

<div class="mt-3">
  {#if isDetailsEnabled && !isLoadingStatuses}
    <p>
      Viser {sortedStudents.length} elev{sortedStudents.length === 1 ? '' : 'er'}
    </p>

    <p>
      <pkt-checkbox
        label="Inkludér bare fag der minst én elev er i fare"
        aria-label="Inkludér bare fag der minst én elev er i fare"
        labelPosition="right"
        layout="horizontal"
        checked={isOnlyRiskySubjectsEnabled}
        onchange={() => (isOnlyRiskySubjectsEnabled = !isOnlyRiskySubjectsEnabled)}
      ></pkt-checkbox>
    </p>

    {#if isCategoryOfRiskType}
      <ButtonMini
        options={{
          title: 'Last ned CSV',
          skin: 'primary',
          iconName: 'download',
          variant: 'icon-left',
          classes: 'mb-3',
          onClick: () => downloadStudentData(),
        }}
      >
        Last ned CSV for dette utvalget
      </ButtonMini>
    {/if}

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
      <button
        class="item header header-row sortable"
        onclick={() => handleHeaderClick('name')}
        title="Sorter etter elevnavn"
      >
        <span class="column-header">
          Navn{getSortIndicator('name')}
        </span>
      </button>

      {#each filteredSubjects as subject (subject.id)}
        <button
          class="item header header-row sortable"
          onclick={() => handleHeaderClick(subject.id)}
          title="Sorter etter antall {t('status', { form: 'plu-indef' })} i {getSubjectName(
            subject
          )}"
        >
          <span class="column-header">
            {getSubjectName(subject)}{getSortIndicator(subject.id)}
          </span>
        </button>
      {/each}
      {#each sortedStudents as student (student.id)}
        <span class="item student-name">
          <UserNameLink user={student} />
        </span>

        <!-- Read the shared status map once per row, so cells don't each depend on it -->
        {@const statusesBySubjectIndex = filteredSubjects.map(
          subject => statusesByStudentIdAndSubjectId[`${student.id}:${subject.id}`]
        )}
        {#each filteredSubjects as subject, subjectIndex}
          {@const statuses = statusesBySubjectIndex[subjectIndex]}
          {#if statuses?.length}
            <span class="item">
              {#each statuses as status}
                <span class="me-1" title={status.title + ' i ' + subject.grepCode}>
                  <MasterySchemaLevel
                    masteryValue={status.masteryValue}
                    masterySchemaId={status.masterySchemaId}
                  />
                </span>
              {/each}
            </span>
          {:else}
            <span class="item">-</span>
          {/if}
        {/each}
      {/each}
    </div>
  {/if}
</div>

<style>
  .scroll-mirror {
    overflow-x: auto;
    overflow-y: hidden;
  }

  .students-grid {
    display: grid;
    overflow-x: auto;
    align-items: start;
    gap: 0;
  }

  .students-grid :global(.item) {
    padding: 0.5rem;
    border-bottom: 1px solid var(--bs-border-color);
    min-height: 3.7rem;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .students-grid .item.header-row {
    padding: 0.3rem;
    background-color: var(--bs-light);
    font-weight: 800;
    align-self: stretch;
    align-items: stretch;
    min-height: 2.5rem;
    position: sticky;
    top: 0;
    z-index: 10;
  }

  .students-grid :global(.item.header:first-child),
  .students-grid :global(.item.student-name) {
    justify-content: flex-start;
  }

  .sortable {
    cursor: pointer;
    border: none;
    background-color: var(--bs-light);
    font-weight: 800;
  }

  .sortable:hover {
    background-color: var(--bs-gray-300);
  }

  .column-header {
    overflow-wrap: break-word;
    width: 100%;
    font-size: 0.8rem;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 0.1rem 0.5rem 0.1rem 0.5rem;
    background-color: color-mix(
      in srgb,
      var(--pkt-color-surface-strong-light-green) 70%,
      transparent
    );
    border: 1px solid var(--pkt-color-grays-gray-100);
    z-index: 2;
  }

  .group-count {
    width: 3rem;
  }

  .fixed-layout {
    table-layout: fixed;
  }

  .col-checkbox {
    width: 2.5rem;
  }

  .col-label {
    width: 40%;
  }

  .table-header {
    text-align: left;
  }
</style>
