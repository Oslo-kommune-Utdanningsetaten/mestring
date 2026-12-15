<script lang="ts">
  import type {
    ObservationType,
    GoalType,
    UserType,
    GroupType,
    TagCollectionType,
  } from '../../generated/types.gen'
  import type { MasterySchemaWithConfig } from '../../types/models'
  import {
    observationsCreate,
    observationsUpdate,
    observationsList,
    tagCollectionsList,
  } from '../../generated/sdk.gen'

  import { useMasteryCalculations } from '../../utils/masteryHelpers'
  import { dataStore, currentUser, currentSchool } from '../../stores/data'
  import { localStorage } from '../../stores/localStorage'
  import { getPreferredCreatedParams } from '../../stores/localStorageFunctions'
  import { addAlert } from '../../stores/alerts'
  import { trackEvent } from '../../stores/analytics'
  import { t } from '../../stores/translations'

  import ButtonMini from '../ButtonMini.svelte'
  import MasteryValueInput from '../MasteryValueInput.svelte'
  import Tags from '../Tags.svelte'

  const {
    student,
    goal,
    observation,
    masterySchema: masterySchemaProp,
    isPreviewModeEnabled = false,
    onDone,
  }: {
    student: UserType
    goal: GoalType | null
    observation: Partial<ObservationType> & { masteryValue?: number }
    masterySchema?: MasterySchemaWithConfig | null
    isPreviewModeEnabled?: boolean
    onDone: () => void
  } = $props()

  // Sample tags for preview mode
  const allTagsPreview = ['Reflektert', 'Grundig', 'Nøyaktig', 'Velformulert']
  const selectedTagsPreview = ['Nøyaktig']

  const isObservationUrlEnabled = localStorage<boolean>('isObservationUrlEnabled')
  const isHistoryVisibleOnMasteryInput = localStorage<boolean>('isHistoryVisibleOnMasteryInput')

  const masterySchema: MasterySchemaWithConfig = $derived(
    masterySchemaProp ?? $dataStore.masterySchemas.find(ms => ms.id === goal?.masterySchemaId)
  )
  const calculations = $derived(useMasteryCalculations(masterySchema))
  let localObservation = $state<Partial<ObservationType> & { masteryValue: number }>({
    masteryValue: observation?.masteryValue ?? calculations.defaultValue,
  })
  let formContainer = $state<HTMLElement | null>(null)
  let observations = $state<ObservationType[]>([])
  let tagCollection = $state<TagCollectionType | undefined>(undefined)

  const studentFirstName = $derived(student?.name.split(' ')[0] || 'eleven')

  const subject = $derived.by(() => {
    if (!goal) return undefined
    let subjectId = undefined
    if (goal.groupId) {
      // Subject via group
      const group = $currentUser.allGroups.find((g: GroupType) => g.id === goal.groupId)
      subjectId = group?.subjectId
    } else {
      // Subject directly from subjectId
      subjectId = goal.subjectId
    }
    return subjectId && $dataStore.subjects.find(s => s.id === goal.subjectId)
  })

  const fetchObservations = async () => {
    try {
      const observationsResult = await observationsList({
        query: {
          school: $currentSchool.id,
          student: student?.id,
          goal: goal?.id,
          ...getPreferredCreatedParams(),
        },
      })
      observations = observationsResult.data || []
      // If the current observation has an id (is being edited) filter out observations from a later date than the current observation,
      if (observation?.id) {
        observations = observations.filter(
          o => observation.createdAt && new Date(o.createdAt) <= new Date(observation.createdAt)
        )
      }
      // sort by createdAt in ascending order
      observations = observations.sort(
        (a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime()
      )
    } catch (error) {
      console.error('Error fetching observations:', error)
    }
  }

  const fetchTags = async () => {
    try {
      const tagCollectionResult = await tagCollectionsList({
        query: { subject: subject.id, school: $currentSchool.id },
      })
      tagCollection = (tagCollectionResult.data || [])[0] as TagCollectionType | undefined
    } catch (error) {
      console.error(`Could not fetch tags for subject ${subject.id}`, error)
    }
  }

  const handleTagsChange = (selectedTags: string[]) => {
    localObservation.tags = selectedTags
    localObservation = { ...localObservation } // Trigger reactivity
  }

  $effect(() => {
    if (subject) {
      fetchTags()
    }
  })

  $effect(() => {
    if ($isHistoryVisibleOnMasteryInput) {
      fetchObservations()
    }
  })

  // Update localObservation when observation prop changes
  $effect(() => {
    localObservation = {
      ...observation,
      tags: observation?.tags ?? [],
      masteryValue: observation?.masteryValue ?? calculations.defaultValue,
    }
  })

  $effect(() => {
    if (formContainer) {
      const id = setTimeout(
        () => formContainer?.querySelector<HTMLElement>('input, textarea')?.focus(),
        300
      )
      return () => clearTimeout(id)
    }
  })

  // Date the observation is about. Defaults to today, but lets a teacher register what happened earlier.
  const toDateInputValue = (date: Date) =>
    `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
  const todayDateString = toDateInputValue(new Date())
  let observedDate = $state<string>(todayDateString)
  const observedDateToIso = (value: string): string => {
    if (!value || value >= todayDateString) return new Date().toISOString()
    return new Date(`${value}T12:00:00`).toISOString()
  }

  const handleToggleVisibility = () => {
    localObservation.isVisibleToStudent = !localObservation.isVisibleToStudent
    localObservation = { ...localObservation } // Trigger reactivity
  }

  const handleSave = async () => {
    localObservation.studentId = student?.id
    localObservation.goalId = goal?.id
    let action = undefined
    try {
      if (localObservation.id) {
        await observationsUpdate({
          path: { id: localObservation.id },
          body: localObservation as any,
        })
        trackEvent('Observations', 'Update')
        action = 'Oppdaterte'
      } else {
        localObservation.observedAt = observedDateToIso(observedDate) // only set when creating a new observation
        await observationsCreate({
          body: localObservation as any,
        })
        trackEvent('Observations', 'Create')
        action = 'Opprettet ny'
      }
      addAlert({
        type: 'success',
        message: `${action} ${t('observation', { form: 'sin-indef' })} for ${student.name}.`,
      })
      onDone()
    } catch (error) {
      console.error('Error saving Observation:', error)
      addAlert({
        type: 'danger',
        message: `Noe gikk galt ved lagring av ${t('observation', { form: 'sin-indef' })} for ${student.name}.`,
      })
    }
  }
</script>

<div class="observation-edit p-4" bind:this={formContainer}>
  {#if localObservation}
    <h3 title={masterySchema.title}>
      {localObservation.id ? 'Redigerer' : 'Ny'}
      {t('observation', { form: 'sin-indef' })}
    </h3>

    {#if masterySchema?.config?.isMasteryValueInputEnabled}
      <div class="mt-4 mb-5">
        <label for="mastery-value" class="form-label">
          Hvor godt mestrer {student?.name}
          {#if goal?.title}
            <mark>
              {goal?.title}
            </mark>
          {:else}
            dette {t('goal', { form: 'sin-def' })}?
          {/if}
        </label>
        <MasteryValueInput
          {masterySchema}
          {observations}
          bind:value={localObservation.masteryValue}
        />
      </div>
    {/if}

    {#if $currentSchool.isServiceEnabledForStudents && !$currentUser.isStudent}
      <pkt-checkbox
        class="ms-auto"
        label={localObservation.isVisibleToStudent ? 'Synlig for eleven' : 'IKKE synlig for eleven'}
        labelPosition="right"
        isSwitch="true"
        aria-checked={localObservation.isVisibleToStudent}
        checked={localObservation.isVisibleToStudent}
        onchange={() => handleToggleVisibility()}
      ></pkt-checkbox>
    {/if}

    {#if !localObservation.id && !isPreviewModeEnabled}
      <div class="form-group mt-4">
        <label for="observed-date" class="form-label">
          Dato for {t('observation', { form: 'sin-indef' })}
        </label>
        <input
          id="observed-date"
          type="date"
          class="form-control w-auto rounded-0 border-2 border-primary"
          max={todayDateString}
          bind:value={observedDate}
        />
      </div>
    {/if}

    {#if masterySchema?.config?.isSubjectTagsEnabled}
      {@const allTags = isPreviewModeEnabled
        ? allTagsPreview
        : ((tagCollection?.tags || []) as string[])}
      {@const selectedTags = isPreviewModeEnabled
        ? selectedTagsPreview
        : ((localObservation?.tags || []) as string[])}
      <div class="mt-5 mb-3">
        <Tags tags={allTags} {selectedTags} onChange={handleTagsChange} />
      </div>
    {/if}

    {#if masterySchema?.config?.isMasteryDescriptionInputEnabled}
      <div class="form-group">
        <label for="description" class="form-label visually-hidden">
          Beskrivelse/tilbakemelding
        </label>
        <textarea
          id="description"
          class="form-control rounded-0 border-2 border-primary"
          bind:value={localObservation.masteryDescription}
          placeholder="Kort beskrivelse av hva {studentFirstName} får til"
          rows="4"></textarea>
      </div>
    {/if}

    {#if masterySchema?.config?.isFeedforwardInputEnabled}
      <div class="form-group">
        <label for="feedforward" class="form-label visually-hidden">Fremovermelding</label>
        <textarea
          id="feedforward"
          class="form-control rounded-0 border-2 border-primary"
          bind:value={localObservation.feedforward}
          placeholder="Konkret, hva trenger {studentFirstName} nå?"
          rows="4"></textarea>
      </div>
    {/if}

    {#if $isObservationUrlEnabled}
      <div class="form-group">
        <label for="productUrl" class="form-label visually-hidden">Lenke</label>
        <input
          id="goalTitle"
          type="text"
          class="form-control rounded-0 border-2 border-primary input-field"
          bind:value={localObservation.productUrl}
          placeholder="Lenke til prosjekt, produkt, lyd, video el.l."
        />
      </div>
    {/if}

    {#if !isPreviewModeEnabled}
      <div class="d-flex gap-2 justify-content-start mt-4">
        <ButtonMini
          options={{
            title: 'Lagre',
            iconName: 'check',
            skin: 'primary',
            variant: 'label-only',
            classes: 'me-2 mt-2',
            onClick: () => handleSave(),
          }}
        >
          Lagre
        </ButtonMini>

        <ButtonMini
          options={{
            title: 'Avbryt',
            iconName: 'close',
            skin: 'secondary',
            variant: 'label-only',
            classes: 'm-2',
            onClick: () => onDone(),
          }}
        >
          Avbryt
        </ButtonMini>
      </div>
    {/if}
  {:else}
    No observation...
  {/if}
</div>

<style>
  label {
    font-weight: 800;
  }

  .observation-edit {
    width: 100%;
    max-width: 100%;
  }

  .form-group {
    margin-top: 2.5rem;
  }

  textarea {
    font-size: 1.2rem;
  }
</style>
