<script lang="ts">
  import { useTinyRouter } from 'svelte-tiny-router'
  import { currentUser } from '../stores/data'
  import { login } from '../stores/auth'
  import GroupsCompact from '../components/GroupsCompact.svelte'
  import ObservationsLatest from '../components/ObservationsLatest.svelte'
  import ObservationsStale from '../components/ObservationsStale.svelte'
  import ButtonMini from '../components/ButtonMini.svelte'
  import StudentSubjects from '../components/StudentSubjects.svelte'

  const router = useTinyRouter()
  const errorFromUrl = $derived(router.getQueryParam('error'))
</script>

{#if $currentUser}
  <ObservationsStale />
  <GroupsCompact />
  {#if $currentUser.isStudent && !$currentUser.isTeacher}
    <StudentSubjects student={$currentUser} />
  {/if}
  <ObservationsLatest />
{:else}
  <h2 class="mb-4">Hei på deg!</h2>
  {#if errorFromUrl === 'login_failed'}
    <p>
      Humf, login mislyktes. Sannsynligvis fordi skolen din ikke er aktivert. Eller fordi du ikke er
      tilknyttet skolen.
    </p>
  {:else}
    <p>Du er visst ikke logget inn.</p>
    <p>{errorFromUrl}</p>
  {/if}
  <div>
    <ButtonMini
      options={{
        title: 'Logg inn!',
        iconName: 'login',
        skin: 'primary',
        variant: 'label-only',
        onClick: () => login(),
      }}
    >
      Logg inn!
    </ButtonMini>
  </div>
{/if}

<style>
</style>
