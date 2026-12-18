<script lang="ts">
  import type { ObservationType, GoalType, UserType } from '../generated/types.gen'
  import type { ObservationWithTagsArray } from '../types/models'

  import { dataStore } from '../stores/data'
  import { goalsRetrieve, observationsList, usersList } from '../generated/sdk.gen'
  import { USER_ROLES } from '../utils/constants'
  import { getPreferredCreatedParams } from '../stores/localStorageFunctions'
  import { t } from '../stores/translations'

  import UserTag from './UserTag.svelte'
  import SubjectTag from './SubjectTag.svelte'
  import Link from './Link.svelte'
  import ObservationCard from './ObservationCard.svelte'

  const limit = 10
  let { masterySchemas, currentSchool, currentUser, subjects } = $derived($dataStore)
  let observations = $state<ObservationWithTagsArray[]>([])
  let cachedGoals = $state<Record<string, GoalType>>({})
  let studentsById = $state<Record<string, any>>({})

  let viewMode = $derived(
    currentUser.isSuperadmin || currentUser.isSchoolAdmin || currentUser.isSchoolInspector
      ? 'school'
      : currentUser.isTeacher
        ? 'teacher'
        : currentUser.isStudent
          ? 'student'
          : null
  )

  const fetchObservations = async () => {
    try {
      const query: { school: string } & Record<string, any> = {
        limit,
        school: currentSchool.id,
        ...getPreferredCreatedParams(),
      }
      if (viewMode === 'teacher') {
        query.created_by = currentUser?.id
      } else if (viewMode === 'student') {
        query.student = currentUser?.id
      }
      const result = await observationsList({ query })
      observations = (result.data || []).sort(
        (a: ObservationType, b: ObservationType) =>
          new Date(b?.observedAt ?? 0).getTime() - new Date(a?.observedAt ?? 0).getTime()
      )
      const studentIds = Array.from(new Set(observations.map(o => o.studentId)))
      const studentsResult = await usersList({
        query: { school: currentSchool.id, ids: studentIds.join(',') },
      })
      studentsById = (studentsResult.data || []).reduce(
        (acc, student: UserType) => {
          acc[student.id] = student
          return acc
        },
        {} as Record<string, any>
      )
    } catch (error) {
      console.error('Error fetching observations:', error)
    }
  }

  const lookUpGoal = async (goalId: string) => {
    try {
      const result = await goalsRetrieve({ path: { id: goalId } })
      if (result.data) {
        cachedGoals[goalId] = result.data
        cachedGoals = { ...cachedGoals } // Trigger reactivity
      }
    } catch (error) {
      console.error('Error fetching goal:', error)
    }
  }

  const getMasterySchemaForObservation = (observation: ObservationType) => {
    const goal = cachedGoals[observation.goalId]
    return masterySchemas.find(ms => ms.id === goal?.masterySchemaId)
  }

  const removeObservation = async (observationId: string) => {
    observations = observations.filter(obs => obs.id !== observationId)
  }

  $effect(() => {
    if (currentSchool) {
      fetchObservations()
    }
  })
</script>

<section class="py-4">
  <h2 title="{viewMode} mode">Siste {t('observation', { form: 'plu-indef' })}</h2>

  {#if observations.length < 1}
    <div class="mt-3">🫤 Her var det lite, gitt.</div>
  {:else}
    {#each observations as observation}
      {#snippet header()}
        <div class="observation-header-row">
          <!-- Student -->
          {#if viewMode !== 'student'}
            <UserTag
              userId={observation.studentId}
              role={USER_ROLES.STUDENT}
              href="/students/{observation.studentId}"
            />
          {/if}

          <!-- Subject -->
          <SubjectTag subjectId={observation.subjectId} />

          <!-- Goal -->
          {#if cachedGoals[observation.goalId]}
            <span class="observation-goal">
              <Link to={`/students/${observation.studentId}/?expanded=${observation.goalId}`}>
                {cachedGoals[observation.goalId].title || cachedGoals[observation.goalId].sortOrder}
              </Link>
            </span>
          {:else}
            {void lookUpGoal(observation.goalId)}
            <span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
          {/if}
        </div>
      {/snippet}

      <div class="card shadow-sm mt-4 p-3">
        <ObservationCard
          {observation}
          {header}
          masterySchema={getMasterySchemaForObservation(observation)}
          goal={cachedGoals[observation.goalId]}
          student={studentsById[observation.studentId]}
          subject={subjects.find(s => s.id === observation.subjectId)}
          onRefresh={() => fetchObservations()}
          onDelete={() => removeObservation(observation.id)}
        />
      </div>
    {/each}
  {/if}
</section>

<style>
  .observation-header-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
  }

  .observation-goal {
    font-weight: 700;
    line-height: 1.3;
  }
</style>
