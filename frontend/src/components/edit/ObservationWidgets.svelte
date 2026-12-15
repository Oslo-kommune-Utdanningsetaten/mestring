<script lang="ts">
  import '@oslokommune/punkt-elements/dist/pkt-icon.js'
  import type { ObservationType, GoalType, UserType, SubjectType } from '../../generated/types.gen'
  import type { GoalDecorated } from '../../types/models'
  import { observationsDestroy } from '../../generated/sdk.gen'

  import { hasUserAccessToFeature } from '../../stores/access'
  import { addAlert } from '../../stores/alerts'
  import { trackEvent } from '../../stores/analytics'
  import { t } from '../../stores/translations'

  import Link from '../Link.svelte'
  import ObservationEdit from './ObservationEdit.svelte'
  import ButtonIcon from '../ButtonIcon.svelte'
  import Offcanvas from '../Offcanvas.svelte'
  import ObservationView from '../ObservationView.svelte'

  const {
    observation,
    goal,
    student,
    subject,
    onRefreshRequired = () => {},
    onDeleteRequired = () => {},
    widgets,
  }: {
    observation?: ObservationType
    goal: GoalType
    student: UserType
    subject: SubjectType
    onRefreshRequired?: Function
    onDeleteRequired?: Function
    widgets: Array<'create' | 'update' | 'delete' | 'view' | 'productUrl'>
  } = $props()

  let observationWip = $state<ObservationType | {} | null>(null)
  let isObservationEditorOpen = $state<boolean>(false)
  let isObservationViewerOpen = $state<boolean>(false)
  let goalForObservation = $state<GoalDecorated | null>(null)

  const handleCreateObservation = (goal: GoalDecorated) => {
    const prevousObservations = goal?.observations || []
    const previousObservation = prevousObservations[prevousObservations.length - 1]
    // prefill with value from previous observation, minus productUrl
    observationWip = { masteryValue: previousObservation?.masteryValue || null, productUrl: null }
    goalForObservation = { ...goal }
    isObservationEditorOpen = true
  }

  const handleEditObservation = (observation: ObservationType | null, goal: GoalDecorated) => {
    // update existing observation
    observationWip = observation
    goalForObservation = { ...goal }
    isObservationEditorOpen = true
  }

  const handleViewObservation = (observation: ObservationType, goal: GoalType) => {
    if (observation) {
      observationWip = observation
      isObservationViewerOpen = true
      goalForObservation = { ...goal }
    } else {
      addAlert({
        type: 'danger',
        message: `Kunne ikke finne ${t('observation', { form: 'sin-indef' })}. Hvis du mener dette er en feil, kontakt support.`,
      })
    }
  }

  const handleDeleteObservation = async (observationId: string) => {
    try {
      await observationsDestroy({ path: { id: observationId } })
      addAlert({
        type: 'success',
        message: `Slettet ${t('observation', { form: 'sin-indef' })}`,
      })
      trackEvent('Observations', 'Delete')
      onDeleteRequired()
    } catch (error) {
      console.error('Error deleting observation:', error)
      addAlert({
        type: 'danger',
        message: `Kunne ikke slette ${t('observation', { form: 'sin-indef' })}. Hvis du mener dette er en feil, kontakt support.`,
      })
    }
  }
</script>

<span class="observation-widgets">
  <!-- View observation widget -->
  {#if observation && widgets.includes('view')}
    <ButtonIcon
      options={{
        iconName: 'document-text',
        title: `Se ${t('observation', { form: 'sin-indef' })}`,
        classes: 'bordered',
        onClick: () => handleViewObservation(observation, goal),
      }}
    />
  {/if}

  <!-- Create observation widget -->
  {#if widgets.includes('create') && $hasUserAccessToFeature( 'observation', 'create', { groupId: goal.groupId, subjectId: subject.id, studentGroupIds: student.groupIds, studentId: student.id } )}
    <ButtonIcon
      options={{
        iconName: 'bullseye',
        title: `Ny ${t('observation', { form: 'sin-indef' })}`,
        classes: 'bordered',
        disabled: !goal.isRelevant,
        onClick: () => handleCreateObservation(goal),
      }}
    />
  {/if}

  <!-- Edit observation widget -->
  {#if observation && widgets.includes('update') && $hasUserAccessToFeature( 'observation', 'update', { groupId: goal.groupId, subjectId: subject.id, createdById: observation.createdById, studentId: student.id, studentGroupIds: student.groupIds } )}
    <ButtonIcon
      options={{
        iconName: 'document-edit',
        title: `Rediger ${t('observation', { form: 'sin-indef' })}`,
        classes: 'bordered',
        onClick: () => handleEditObservation(observation, goal),
      }}
    />
  {/if}

  <!-- Delete observation widget -->
  {#if observation && widgets.includes('delete') && $hasUserAccessToFeature( 'observation', 'update', { groupId: goal.groupId, subjectId: subject.id, createdById: observation.createdById, studentId: student.id, studentGroupIds: student.groupIds } )}
    {#key observation.id}
      <ButtonIcon
        options={{
          iconName: 'trash-can',
          title: `Slett ${t('observation', { form: 'sin-indef' })}`,
          classes: 'bordered',
          onClick: () => handleDeleteObservation(observation.id),
          delayActionFor: 2,
        }}
      />
    {/key}
  {/if}

  <!-- Product URL observation widget -->
  {#if widgets.includes('productUrl') && observation?.productUrl}
    <Link
      to={observation.productUrl}
      iconName="link"
      title="Lenke til elevprodukt"
      classes="bordered"
    />
  {/if}
</span>

<!-- offcanvas for creating/editing observations -->
<Offcanvas
  bind:isOpen={isObservationEditorOpen}
  ariaLabel="Rediger {t('observation', { form: 'sin-indef' })}"
  onClosed={() => {
    observationWip = null
    onRefreshRequired()
  }}
>
  {#if observationWip}
    <ObservationEdit
      {student}
      observation={{
        ...observationWip,
        masteryValue: (observationWip as ObservationType).masteryValue ?? undefined,
      }}
      goal={goalForObservation}
      onDone={() => {
        observationWip = null
        isObservationEditorOpen = false
        onRefreshRequired()
      }}
    />
  {/if}
</Offcanvas>

<!-- offcanvas for viewing observations -->
<Offcanvas
  bind:isOpen={isObservationViewerOpen}
  ariaLabel="Se {t('observation', { form: 'sin-indef' })}"
  onClosed={() => {
    observationWip = null
  }}
>
  {#if observationWip}
    <ObservationView
      {student}
      observation={observationWip as ObservationType}
      goal={goalForObservation}
      onDone={() => {
        observationWip = null
        isObservationViewerOpen = false
      }}
    />
  {/if}
</Offcanvas>

<style>
  .observation-widgets {
    display: inline-flex;
    gap: 0.5rem;
  }
</style>
