<script lang="ts">
  import type {
    StatusType,
    SubjectType,
    UserType,
    ObservationType,
    GoalType,
    StatusCategoryType,
  } from '../../generated/types.gen'
  import type { MasterySchemaWithConfig, GoalDecorated } from '../../types/models'
  import type { StatusTitleInput } from '../../types/models'
  import { statusCreate, statusUpdate, usersRetrieve } from '../../generated/sdk.gen'

  import {
    areSchemaValuesConsistent,
    useMasteryCalculations,
    isValueInputVertical,
  } from '../../utils/masteryHelpers'
  import { dataStore, currentUser } from '../../stores/data'
  import {
    fetchGoalsForSubjectAndStudent,
    formatDateHumanly,
    subjectsInCommon,
    generateStatusTitle,
    getDateSpanForStatusCategory,
  } from '../../utils/functions'
  import { MISSING_REASON_NO_OBSERVATIONS } from '../../utils/constants'
  import { localStorage } from '../../stores/localStorage'
  import { addAlert } from '../../stores/alerts'
  import { trackEvent } from '../../stores/analytics'
  import { t } from '../../stores/translations'

  import ButtonMini from '../ButtonMini.svelte'
  import ButtonIcon from '../ButtonIcon.svelte'
  import MasteryValueInput from '../MasteryValueInput.svelte'
  import MasteryLevelBadge from '../MasteryLevelBadge.svelte'
  import MasteryBarChart from '../MasteryBarChart.svelte'
  import AuthorInfo from '../AuthorInfo.svelte'

  let {
    status,
    onDone,
  }: {
    status: Partial<StatusType> & { masteryValue: number }
    onDone: () => void
  } = $props()

  const isMasteryBarChartVisible = localStorage<boolean>('isMasteryBarChartVisible')

  let localStudent = $state<UserType | null>(null)
  let localStatus = $state<Partial<StatusType> & { masteryValue: number }>({
    ...status,
    createdById: status.createdById || $currentUser.id,
  })
  let studentGoals = $state<GoalDecorated[] | null>([])
  let isGoalSectionExpanded = $state<boolean>(false)
  let validationErrors = $state<{ beginAt?: string; endAt?: string }>({})

  let selectableSubjects = $derived(
    subjectsInCommon($dataStore.currentUser, localStudent!, $dataStore.subjects)
  )

  let subject: SubjectType | undefined = $derived.by(() => {
    if (status.subjectId && selectableSubjects?.length) {
      return selectableSubjects.find((s: SubjectType) => s.id === status.subjectId)
    }
    return undefined
  })

  let selectableStatusCategories = $derived(
    $dataStore.statusCategories
      .filter(
        // If status has a subjectId, only show subject-specific categories
        // If it doesn't, only show non-subject-specific categories
        (cat: StatusCategoryType) => !!localStatus.subjectId === cat.isSubjectSpecific
      )
      .filter((cat: StatusCategoryType) => !!cat.isEnabled)
  )
  const studentFirstName = $derived(localStudent?.name.split(' ')[0] || 'eleven')

  const goalSectionToggleOptions = $derived.by(() => {
    return {
      iconName: `chevron-thin-${isGoalSectionExpanded ? 'up' : 'down'}`,
      title: `${isGoalSectionExpanded ? 'Skjul' : 'Vis'} ${t('goal', { form: 'plu-indef' })}`,
      onClick: () => toggleGoalsExpansion(),
    }
  })

  let currentStatusCategory = $derived(
    $dataStore.statusCategories.find(cat => cat.id === localStatus.categoryId)
  )
  const isCategoryOfRiskType = $derived(currentStatusCategory?.name.startsWith('risk-'))

  let currentMasterySchema: MasterySchemaWithConfig = $derived.by(() => {
    const schemaId = localStatus.masterySchemaId || currentStatusCategory?.masterySchemaId
    return (
      $dataStore.masterySchemas.find(ms => ms.id === schemaId) || $dataStore.defaultMasterySchema
    )
  })
  const calculations = $derived(useMasteryCalculations(currentMasterySchema))

  const getMasterySchemaForGoal = (goal: GoalType) => {
    return $dataStore.masterySchemas.find(ms => ms.id === goal.masterySchemaId)
  }

  const fetchStudentData = async () => {
    const { studentId } = status
    if (!studentId) return
    const userResult = await usersRetrieve({ path: { id: studentId } })
    const currentSchoolId = $dataStore.currentSchool?.id
    localStudent = userResult.data!
    if (!localStudent || !subject) return
    const [goalsIndividual, goalsGroup] = await Promise.all([
      fetchGoalsForSubjectAndStudent(
        subject.id,
        studentId,
        currentSchoolId,
        $dataStore.currentUser.allGroups,
        { areOldGoalsIncluded: true, individual: 'only' }
      ),
      fetchGoalsForSubjectAndStudent(
        subject.id,
        studentId,
        currentSchoolId,
        $dataStore.currentUser.allGroups,
        { areOldGoalsIncluded: false, individual: 'exclude' }
      ),
    ])
    studentGoals = [...goalsIndividual, ...goalsGroup]
    localStatus = getUpdatedStatus()
  }

  const generateTitle = (): string => {
    const statusCategory = selectableStatusCategories.find(cat => cat.id === localStatus.categoryId)
    return generateStatusTitle(localStatus as StatusTitleInput, statusCategory)
  }

  const handleGenerateTitle = () => {
    localStatus = {
      ...localStatus,
      title: generateTitle(),
    }
  }

  const handleCategoryChange = () => {
    if (localStatus.categoryId) {
      // category has been selected, save preference
      localStorage('preferredStatusCategoryId').set(localStatus.categoryId)
    } else {
      // category has been unset, remove preference
      localStorage('preferredStatusCategoryId').remove()
    }
    // update fields according to new category
    localStatus = getUpdatedStatus()
  }

  const toggleGoalsExpansion = () => {
    isGoalSectionExpanded = !isGoalSectionExpanded
  }

  const handleSave = async () => {
    validationErrors = {}
    if (!localStatus.beginAt) {
      validationErrors.beginAt = 'Fra-dato er påkrevd'
    }
    if (!localStatus.endAt) {
      validationErrors.endAt = 'Til-dato er påkrevd'
    }
    if (localStatus.beginAt && localStatus.endAt) {
      const beginDate = new Date(localStatus.beginAt)
      const endDate = new Date(localStatus.endAt)
      if (beginDate > endDate) {
        validationErrors.endAt = 'Til-dato må være etter Fra-dato'
      }
    }
    // Stop if validation fails
    if (Object.keys(validationErrors).length > 0) {
      return
    }

    localStatus.studentId = localStudent?.id
    localStatus.schoolId = $dataStore.currentSchool?.id
    localStatus.title = localStatus.title?.trim() || generateTitle()
    let action = undefined

    try {
      if (localStatus.id) {
        await statusUpdate({
          path: { id: localStatus.id },
          body: localStatus as any,
        })
        trackEvent('Status', 'Update')
        action = 'Oppdaterte'
      } else {
        await statusCreate({
          body: localStatus as any,
        })
        trackEvent('Status', 'Create')
        action = 'Opprettet ny'
      }
      addAlert({
        type: 'success',
        message: `${action} ${t('status', { form: 'sin-indef' })} for ${localStudent?.name}.`,
      })
      onDone()
    } catch (error) {
      console.error('Error saving status:', error)
      addAlert({
        type: 'danger',
        message: `Noe gikk galt ved lagring av ${t('status', { form: 'sin-indef' })} for ${localStudent?.name}.`,
      })
    }
  }

  const getUpdatedStatus = (): Partial<StatusType> & { masteryValue: number } => {
    const updatedStatus = { ...localStatus }
    const statusCategory = $dataStore.statusCategories.find(
      cat => cat.id === localStatus.categoryId
    )
    updatedStatus.title = generateTitle()
    if (statusCategory) {
      // a status category has been selected - update mastery schema and dates according to category
      const currentMasterySchema = $dataStore.masterySchemas.find(
        ms => ms.id === localStatus.masterySchemaId
      )
      const nextMasterySchema = $dataStore.masterySchemas.find(
        ms => ms.id === statusCategory.masterySchemaId
      )
      if (!areSchemaValuesConsistent([currentMasterySchema, nextMasterySchema])) {
        updatedStatus.masteryValue = calculations.defaultValue // Reset mastery value if schemas are inconsistent
      }
      updatedStatus.masterySchemaId = statusCategory.masterySchemaId

      if (!statusCategory.isSubjectSpecific) {
        updatedStatus.subjectId = null // Unset subject for non-subject-specific category
      }
      const { beginAt, endAt } = getDateSpanForStatusCategory(statusCategory.name)
      updatedStatus.beginAt = beginAt
      updatedStatus.endAt = endAt
    } else {
      // no category selected - use input values and defaults
      updatedStatus.masterySchemaId = $dataStore.defaultMasterySchema.id
      updatedStatus.subjectId = subject?.id
      updatedStatus.beginAt = status.beginAt?.split('T')[0]
      updatedStatus.endAt = status.endAt?.split('T')[0]
    }
    return updatedStatus as Partial<StatusType> & { masteryValue: number }
  }

  $effect(() => {
    if (status.studentId && !localStudent) {
      fetchStudentData()
    }
  })
</script>

<div class="status-edit">
  <!-- Header -->
  <div class="p-4 pb-3 border-bottom border-3 border-primary">
    <h2 class="fs-5 fw-semibold mb-0">
      {#if currentStatusCategory}
        {currentStatusCategory.title} [{currentStatusCategory.name}]
      {:else}
        {localStatus.id ? 'Redigerer' : 'Ny'} status
      {/if}
      for
      <mark>{localStudent?.name}</mark>
      {#if localStatus.subjectId}
        i faget <mark>{subject?.shortName || subject?.displayName}</mark>
      {/if}
    </h2>
    {#if localStatus.beginAt || localStatus.endAt}
      <p class="small text-muted mt-1 mb-0">
        {localStatus.title} [{formatDateHumanly(localStatus.beginAt) || '?'} – {formatDateHumanly(
          localStatus.endAt
        ) || '?'}]
      </p>
    {/if}
    <p class="small text-muted mt-1 mb-0">
      <AuthorInfo item={localStatus as StatusType} />
    </p>
  </div>

  {#if localStatus && localStudent}
    <div class="p-4">
      <!-- Goals, compacted for reference -->
      {#if subject}
        <div class="goals-section bg-light p-3">
          <h3>
            {t('goal', { form: 'plu-indef', capitalize: true })} i
            <mark>{subject?.shortName || subject?.displayName}</mark>
            <ButtonIcon options={goalSectionToggleOptions} />
          </h3>
          {#if !studentGoals}
            <p><em>Eleven har ingen {t('goal', { form: 'plu-indef' })} i dette faget</em></p>
          {/if}

          {#if studentGoals && isGoalSectionExpanded}
            <div class="d-flex flex-column gap-2 mt-2">
              {#each studentGoals as goal}
                <div class="goal-row">
                  {#if goal.isIndividual}
                    <span title="Individuelt {t('goal', { form: 'sin-indef' })}">
                      <pkt-icon name="person"></pkt-icon>
                    </span>
                  {:else}
                    <span title="Gruppe{t('goal', { form: 'sin-indef' })}">
                      <pkt-icon name="group"></pkt-icon>
                    </span>
                  {/if}

                  <span class="goal-title">
                    {#if $dataStore.currentSchool.isGoalTitleEnabled}
                      {goal.title}
                    {:else}
                      {goal.sortOrder}
                    {/if}
                  </span>

                  <span class="goal-stats">
                    <MasteryLevelBadge
                      masteryData={goal.masteryData}
                      masterySchema={getMasterySchemaForGoal(goal)}
                      dataMissingReason={MISSING_REASON_NO_OBSERVATIONS}
                    />
                    {#if $isMasteryBarChartVisible}
                      <MasteryBarChart
                        data={goal.observations?.map((o: ObservationType) => o.masteryValue)}
                        masterySchema={getMasterySchemaForGoal(goal)}
                      />
                    {/if}
                  </span>
                </div>
              {/each}
            </div>
          {/if}
        </div>
      {/if}

      <!-- Form fields -->
      <div class="mt-3">
        <!-- Kategori select, if there are multiple selectable status categories -->
        {#if selectableStatusCategories.length > 1}
          <div class="field-group">
            <label for="categorySelect" class="field-label">Kategori</label>
            <select
              class="form-control rounded-0 border-2 border-primary pkt-input"
              id="categorySelect"
              bind:value={localStatus.categoryId}
              onchange={handleCategoryChange}
            >
              <option value={null} selected={!localStatus.categoryId}>Ingen</option>
              {#each selectableStatusCategories as statusCategory}
                <option
                  value={statusCategory.id}
                  selected={statusCategory.id === localStatus.categoryId}
                >
                  {statusCategory.title} [{statusCategory.name}]
                </option>
              {/each}
            </select>
          </div>
        {/if}

        <!-- Periode -->
        {#if !currentStatusCategory}
          <div class="field-group">
            <span class="field-label">Periode</span>
            <div class="d-flex align-items-end gap-2 flex-wrap">
              <!-- Periode fra -->
              <div class="flex-fill" style="min-width: 140px">
                <label for="beginAt" class="form-label small text-muted mb-1">Fra</label>
                <input
                  id="beginAt"
                  type="date"
                  class="form-control rounded-0 border-2 border-primary"
                  class:is-invalid={validationErrors.beginAt}
                  bind:value={localStatus.beginAt}
                  disabled={!!currentStatusCategory}
                  required
                />
                {#if validationErrors.beginAt}
                  <div class="text-danger small mt-1">{validationErrors.beginAt}</div>
                {/if}
              </div>
              <span class="text-muted pb-2">–</span>

              <!-- Periode til -->
              <div class="flex-fill" style="min-width: 140px">
                <label for="endAt" class="form-label small text-muted mb-1">Til</label>
                <input
                  id="endAt"
                  type="date"
                  class="form-control rounded-0 border-2 border-primary"
                  class:is-invalid={validationErrors.endAt}
                  bind:value={localStatus.endAt}
                  disabled={!!currentStatusCategory}
                  required
                />
                {#if validationErrors.endAt}
                  <div class="text-danger small mt-1">{validationErrors.endAt}</div>
                {/if}
              </div>
            </div>
          </div>
        {/if}

        <!-- Tittel -->
        {#if !currentStatusCategory}
          <div class="field-group">
            <label for="title" class="field-label">Tittel</label>
            <div class="input-with-icon position-relative">
              <input
                id="title"
                type="text"
                class="form-control rounded-0 border-2 border-primary"
                bind:value={localStatus.title}
                placeholder="Angi en tittel"
                disabled={!!currentStatusCategory}
              />
              <ButtonIcon
                options={{
                  iconName: 'arrow-circle',
                  title: 'Foreslå tittel basert på datoer',
                  onClick: () => handleGenerateTitle(),
                }}
              />
            </div>
          </div>
        {/if}

        <!-- Mestring -->
        {#if currentMasterySchema?.config?.isMasteryValueInputEnabled}
          <div class="field-group">
            <span class="field-label">
              {#if isCategoryOfRiskType}
                Status
              {:else}
                Mestring
              {/if}
            </span>
            <div
              class={isValueInputVertical(currentMasterySchema)
                ? 'vertical-value-input'
                : 'horizontal-value-input'}
            >
              <MasteryValueInput
                masterySchema={currentMasterySchema}
                bind:value={localStatus.masteryValue}
              />
            </div>
          </div>
        {/if}

        <!-- Beskrivelse -->
        {#if currentMasterySchema?.config?.isMasteryDescriptionInputEnabled}
          <div class="field-group">
            <label for="description" class="field-label">Beskrivelse</label>
            <textarea
              id="description"
              class="form-control rounded-0 border-2 border-primary"
              bind:value={localStatus.masteryDescription}
              placeholder={isCategoryOfRiskType
                ? 'Beskrivelse, ved behov'
                : 'Konkret, hva mestrer ' + studentFirstName + '?'}
              rows="4"></textarea>
          </div>
        {/if}

        <!-- Fremovermelding -->
        {#if currentMasterySchema?.config?.isFeedforwardInputEnabled}
          <div class="field-group">
            <label for="feedforward" class="field-label">Fremovermelding</label>
            <textarea
              id="feedforward"
              class="form-control rounded-0 border-2 border-primary"
              bind:value={localStatus.feedforward}
              placeholder="Konkret, trenger {studentFirstName} akkurat nå?"
              rows="4"></textarea>
          </div>
        {/if}
      </div>

      <!-- Actions -->
      <div class="d-flex gap-2 pt-4">
        <ButtonMini
          options={{
            title: 'Lagre',
            skin: 'primary',
            variant: 'label-only',
            size: 'medium',
            onClick: () => handleSave(),
          }}
        >
          Lagre
        </ButtonMini>

        <ButtonMini
          options={{
            title: 'Avbryt',
            skin: 'tertiary',
            variant: 'label-only',
            size: 'medium',
            onClick: () => onDone(),
          }}
        >
          Avbryt
        </ButtonMini>
      </div>
    </div>
  {:else}
    No status...
  {/if}
</div>

<style>
  .goals-section h3 {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    text-transform: uppercase;
    font-size: 0.75rem;
    letter-spacing: 0.04em;
    font-weight: 600;
  }

  .goal-row {
    display: grid;
    grid-template-columns: auto minmax(0, 30ch) 1fr;
    gap: 0.75rem;
    padding: 0.5rem 0.75rem;
    background-color: #fff;
    min-height: 2rem;
  }

  .goal-row > * {
    display: flex;
    align-items: center;
  }

  .goal-title {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .goal-stats {
    gap: 0.5rem;
    justify-content: flex-end;
  }

  .field-group {
    padding: 1rem 0;
    border-bottom: 1px solid var(--pkt-color-grays-gray-100, #e6e6e6);
  }

  .field-group:last-child {
    border-bottom: none;
  }

  .field-label {
    display: block;
    font-size: 0.8rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 0.5rem;
  }

  .input-with-icon input {
    padding-right: 2.5rem;
  }

  .input-with-icon :global(.button-icon-wrapper) {
    position: absolute;
    right: 0.5rem;
    top: 50%;
    transform: translateY(-50%);
  }

  textarea {
    font-size: 1.2rem;
  }

  .vertical-value-input {
    height: 25rem;
  }

  .horizontal-value-input {
    height: 10rem;
  }

  @media (max-width: 480px) {
    .goal-row {
    }
  }
</style>
