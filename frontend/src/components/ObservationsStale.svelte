<script lang="ts">
  import '@oslokommune/punkt-elements/dist/pkt-tag.js'
  import type { GroupType, ObservationType, SubjectType, UserType } from '../generated/types.gen'
  import { observationsList, usersList } from '../generated/sdk.gen'
  import { dataStore } from '../stores/data'
  import {
    getPreferredCreatedParams,
    myFavoriteSubjectIds,
    staleObservationDays,
    DEFAULT_STALE_OBSERVATION_DAYS,
  } from '../stores/localStorageFunctions'
  import { GROUP_TYPE_TEACHING, USER_ROLES } from '../utils/constants'
  import {
    lastObservedAt,
    daysSince,
    staleLevel,
    staleSkin,
    staleSortValue,
    daysSinceLabel,
  } from '../utils/lastObserved'
  import { t } from '../stores/translations'
  import Link from './Link.svelte'
  import UserNameLink from './UserNameLink.svelte'

  const rowsShownPerSubject = 6

  type StudentRow = { student: UserType; group: GroupType; days: number | null }
  type SubjectRows = { subject: SubjectType; rows: StudentRow[]; total: number; staleCount: number }

  let { currentSchool, currentUser, subjects } = $derived($dataStore)
  const limitDays = $derived($staleObservationDays || DEFAULT_STALE_OBSERVATION_DAYS)
  const favoriteSubjectIds = $derived($myFavoriteSubjectIds || [])

  // The teacher's own, enabled teaching groups in the subjects they follow
  const followedGroups = $derived(
    (currentUser?.teacherGroups || []).filter(
      (g: GroupType) =>
        g.type === GROUP_TYPE_TEACHING &&
        g.isEnabled !== false &&
        g.isValid !== false &&
        g.subjectId &&
        favoriteSubjectIds.includes(g.subjectId)
    )
  )

  let studentRowsByGroupId = $state<Record<string, StudentRow[]>>({})
  let isLoading = $state(false)

  const fetchGroup = async (group: GroupType): Promise<StudentRow[]> => {
    const [studentsResult, observationsResult] = await Promise.all([
      usersList({
        query: { groups: group.id, school: currentSchool.id, roles: USER_ROLES.STUDENT },
      }),
      observationsList({
        query: { school: currentSchool.id, group: group.id, ...getPreferredCreatedParams() },
      }),
    ])
    const students: UserType[] = studentsResult.data || []
    const observationsByStudentId: Record<string, ObservationType[]> = {}
    // The query may also return observations for students in other groups, they are never looked up
    for (const observation of observationsResult.data || []) {
      ;(observationsByStudentId[observation.studentId] ||= []).push(observation)
    }
    return students.map(student => ({
      student,
      group,
      days: daysSince(lastObservedAt(observationsByStudentId[student.id])),
    }))
  }

  const fetchAll = async () => {
    isLoading = true
    try {
      const entries = await Promise.all(
        followedGroups.map(async (group: GroupType) => [group.id, await fetchGroup(group)] as const)
      )
      studentRowsByGroupId = Object.fromEntries(entries)
    } catch (error) {
      console.error('Error fetching last observed dates:', error)
    } finally {
      isLoading = false
    }
  }

  $effect(() => {
    if (currentSchool && followedGroups.length) {
      fetchAll()
    }
  })

  const subjectRows = $derived.by((): SubjectRows[] =>
    favoriteSubjectIds
      .map((subjectId: string) => subjects.find((s: SubjectType) => s.id === subjectId))
      .filter((subject: SubjectType | undefined): subject is SubjectType => !!subject)
      .map((subject: SubjectType) => {
        const all = followedGroups
          .filter((g: GroupType) => g.subjectId === subject.id)
          .flatMap((g: GroupType) => studentRowsByGroupId[g.id] || [])
          .sort((a: StudentRow, b: StudentRow) => staleSortValue(b.days) - staleSortValue(a.days))
        return {
          subject,
          rows: all.slice(0, rowsShownPerSubject),
          total: all.length,
          staleCount: all.filter((r: StudentRow) =>
            ['never', 'stale'].includes(staleLevel(r.days, limitDays))
          ).length,
        }
      })
      .filter((entry: SubjectRows) => entry.total > 0)
  )
</script>

{#if currentUser?.isTeacher}
  <section class="mt-5">
    <div class="d-flex align-items-baseline justify-content-between flex-wrap gap-2">
      <h2>Lenge siden {t('observation', { form: 'sin-indef' })}</h2>
      <span class="text-muted small">
        Mine fag, grense {limitDays} dager.
        <Link to="/profile">Endre</Link>
      </span>
    </div>

    {#if favoriteSubjectIds.length === 0}
      <div class="alert alert-info mt-3">
        Velg fagene du følger til daglig under <Link to="/profile">Min side</Link>, så ser du her
        hvilke elever du har ventet lengst med å {t('observation', { form: 'sin-indef' })}.
      </div>
    {:else if isLoading && subjectRows.length === 0}
      <div class="spinner-border spinner-border-sm mt-3" role="status">
        <span class="visually-hidden">Henter...</span>
      </div>
    {:else}
      <div class="row g-3 mt-1">
        {#each subjectRows as entry (entry.subject.id)}
          <div class="col-12 col-md-6 col-xl-4">
            <div class="card shadow-sm h-100">
              <div class="card-header d-flex justify-content-between align-items-center">
                <h3 class="mb-0">{entry.subject.displayName || entry.subject.shortName}</h3>
                <span class="small text-muted">
                  {entry.staleCount} av {entry.total} over {limitDays} dager
                </span>
              </div>
              <ul class="list-group list-group-flush">
                {#each entry.rows as row (row.group.id + row.student.id)}
                  <li
                    class="list-group-item d-flex justify-content-between align-items-center gap-2"
                  >
                    <UserNameLink user={row.student} />
                    <pkt-tag skin={staleSkin(row.days, limitDays)}>
                      {daysSinceLabel(row.days)}
                    </pkt-tag>
                  </li>
                {/each}
              </ul>
            </div>
          </div>
        {/each}
      </div>
    {/if}
  </section>
{/if}
