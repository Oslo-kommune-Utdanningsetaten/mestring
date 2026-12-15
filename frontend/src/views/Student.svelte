<script lang="ts">
  import type { GoalCreateType, UserType, SubjectType, GroupType } from '../generated/types.gen'
  import type { AppData } from '../types/models'
  import {
    usersRetrieve,
    goalsCreate,
    goalsList,
    groupsList,
    subjectsList,
  } from '../generated/sdk.gen'

  import {
    getPreferredCreatedParams,
    getPreferredSchoolYear,
  } from '../stores/localStorageFunctions'
  import { SUBJECTS_ALLOWED_CUSTOM } from '../utils/constants'
  import { inferGroupValidityParams } from '../utils/schoolYear'
  import { dataStore } from '../stores/data'
  import { trackEvent } from '../stores/analytics'
  import { t } from '../stores/translations'
  import { myFavoriteSubjectIds } from '../stores/localStorageFunctions'

  import '@oslokommune/punkt-elements/dist/pkt-tabs.js'
  import StudentSubjectGoals from '../components/StudentSubjectGoals.svelte'
  import GoalWidgets from '../components/edit/GoalWidgets.svelte'
  import ButtonMini from '../components/ButtonMini.svelte'
  import GroupTag from '../components/GroupTag.svelte'
  import StudentSVG from '../assets/education.svg.svelte'

  const { studentId }: { studentId: string } = $props()
  const individualGoalcount = 3

  let student = $state<UserType | undefined>(undefined)
  let subjects = $state<SubjectType[]>([])
  let groups = $state<GroupType[]>([])
  let individualStudentGoalsCount = $state<number | undefined>(undefined)
  let isLoading = $state<boolean>(false)
  let { currentSchool } = $derived($dataStore) satisfies AppData

  // Teachers who have picked "Mine fag" on their profile page see those subjects first,
  // the rest of the subjects are one click away
  let isShowingAllSubjects = $state(false)
  const favoriteSubjectIds = $derived($myFavoriteSubjectIds || [])
  const isFilteringSubjects = $derived(
    !!$dataStore.currentUser?.isTeacher &&
      favoriteSubjectIds.length > 0 &&
      subjects.some(s => favoriteSubjectIds.includes(s.id))
  )
  const visibleSubjects = $derived(
    isFilteringSubjects && !isShowingAllSubjects
      ? subjects.filter(s => favoriteSubjectIds.includes(s.id))
      : subjects
  )
  // One tab per subject, only the selected subject's goals are rendered
  let selectedSubjectId = $state<string | null>(null)
  const selectedSubject = $derived(
    visibleSubjects.find(s => s.id === selectedSubjectId) || visibleSubjects[0]
  )
  const hiddenSubjectCount = $derived(subjects.length - visibleSubjects.length)

  const fetchStudentData = async () => {
    isLoading = true
    try {
      const userResult = await usersRetrieve({ path: { id: studentId } })
      student = userResult.data!
      if (student) {
        await Promise.all([fetchSubjects(), fetchGroups(), countStudentGoals()])
      }
    } catch (error) {
      console.error(`Could not load data for student ${studentId}`, error)
    } finally {
      isLoading = false
    }
  }

  const fetchSubjects = async () => {
    try {
      const subjectsResult = await subjectsList({
        query: {
          school: currentSchool.id,
          students: studentId,
          schoolYear: getPreferredSchoolYear(),
        },
      })
      subjects = subjectsResult.data || []
      if (subjects.length === 0 && currentSchool.subjectsAllowed === SUBJECTS_ALLOWED_CUSTOM) {
        // No subjects for this student, but since school allows custom subjects display all those subjects
        subjects = $dataStore.subjects.filter(
          subject => subject.ownedBySchoolId === currentSchool.id
        )
      }
    } catch (error) {
      console.error(`Could not load subjects for ${studentId}`, error)
      subjects = []
    }
  }

  const fetchGroups = async () => {
    try {
      const groupsResult = await groupsList({
        query: {
          user: studentId,
          school: currentSchool.id,
          ...inferGroupValidityParams(getPreferredSchoolYear()),
        },
      })
      groups = groupsResult.data || []
    } catch (error) {
      console.error(`Could not load groups for ${studentId}`, error)
      groups = []
    }
  }

  const countStudentGoals = async () => {
    // fetch all individual goals for the student, any year
    const goalsResult = await goalsList({
      query: {
        school: currentSchool.id,
        student: studentId,
        individual: 'only',
      },
    })
    individualStudentGoalsCount = (goalsResult.data || []).length
  }

  // Creates a hard coded number of individual goals for each custom subjects in the school
  // Hack for Stig skole
  const handleCreateAllIndividualGoals = async () => {
    const studentId = (student as UserType).id
    const schoolSubjects = $dataStore.subjects
    // This works because at this point, schoolSubjects are only custom subjects, not all subjects whatsoever
    const goalPromises = schoolSubjects.flatMap(subject =>
      Array.from({ length: individualGoalcount }, (_, i) => {
        const goal: GoalCreateType = {
          studentId,
          subjectId: subject.id,
          sortOrder: i + 1,
          masterySchemaId: $dataStore.defaultMasterySchema?.id,
          schoolId: currentSchool.id,
          isRelevant: true,
        }
        return goalsCreate({ body: goal }).then(() => {
          trackEvent('Goals', 'Create', 'type', 2)
        })
      })
    )

    await Promise.all(goalPromises)
    fetchStudentData()
  }

  $effect(() => {
    fetchStudentData()
  })
</script>

<section class="py-3">
  {#if isLoading}
    <div class="spinner-border spinner-border-sm" role="status">
      <span class="visually-hidden">Henter elevdata...</span>
    </div>
  {:else if student}
    <div class="d-flex align-items-center gap-3">
      <div class="student-svg" title="Elev" aria-hidden="true">
        <StudentSVG />
      </div>
      <div>
        <h2 class="mb-0" title="Fornavn">
          {student.name.split(' ')[0]}
        </h2>
        <div class="mt-0 text-secondary" title="Etternavn">
          {student.name.split(' ').slice(1).join(' ')}
        </div>
      </div>
    </div>
    <div class="my-3">
      {#each groups as group}
        <span class="me-2">
          <GroupTag
            {group}
            isGroupNameEnabled={true}
            href={`/groups/${group.id}/`}
            classes="mb-2"
          />
        </span>
      {/each}
    </div>

    <!-- Goals and mastery -->
    <div class="card shadow-sm">
      <div class="d-flex align-items-center gap-2 card-header">
        <h2>{t('goal', { form: 'plu-indef', capitalize: true })}</h2>
        {#if individualStudentGoalsCount === 0 && currentSchool.subjectsAllowed === SUBJECTS_ALLOWED_CUSTOM}
          <ButtonMini
            options={{
              iconName: 'goal',
              classes: 'm-2',
              title: `Opprett ${individualGoalcount} individuelle ${t('goal', { form: 'plu-indef' })} for hvert fag`,
              onClick: () => handleCreateAllIndividualGoals(),
              variant: 'icon-left',
              skin: 'primary',
            }}
          >
            Opprett {individualGoalcount} individuelle {t('goal', { form: 'plu-indef' })} for hvert fag
          </ButtonMini>
        {:else}
          <GoalWidgets
            {student}
            masterySchema={$dataStore.defaultMasterySchema?.id}
            isIndividual={true}
            isRelevant={true}
            onRefreshRequired={() => fetchStudentData()}
            widgets={['create']}
          />
        {/if}
      </div>

      {#if subjects.length > 0}
        <ul class="list-group list-group-flush">
          {#if visibleSubjects.length > 1}
            <li class="list-group-item pt-3 pb-0">
              <pkt-tabs
                ontab-selected={(event: CustomEvent) =>
                  (selectedSubjectId = visibleSubjects[event.detail.index]?.id ?? null)}
              >
                {#each visibleSubjects as subject, index (subject.id)}
                  <pkt-tab-item {index} active={selectedSubject?.id === subject.id}>
                    {subject.shortName || subject.displayName}
                  </pkt-tab-item>
                {/each}
              </pkt-tabs>
            </li>
          {/if}
          {#if selectedSubject}
            {#key selectedSubject.id}
              <li class="list-group-item py-3">
                <StudentSubjectGoals subject={selectedSubject} {student} />
              </li>
            {/key}
          {/if}
          {#if isFilteringSubjects && (hiddenSubjectCount > 0 || isShowingAllSubjects)}
            <li class="list-group-item py-3">
              <button
                type="button"
                class="btn btn-outline-primary btn-sm"
                onclick={() => (isShowingAllSubjects = !isShowingAllSubjects)}
              >
                {isShowingAllSubjects ? 'Bare mine fag' : `Vis alle fag (+${hiddenSubjectCount})`}
              </button>
            </li>
          {/if}
        </ul>
      {:else}
        <div class="alert alert-info m-2">
          Ingen {t('goal', { form: 'plu-indef' })} for denne eleven
        </div>
      {/if}
    </div>
  {:else}
    <div class="m-2">Fant ikke eleven</div>
  {/if}
</section>

<style>
  .student-svg > :global(svg) {
    height: 7rem;
  }
</style>
