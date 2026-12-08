<script lang="ts">
  import CircleSVG from '../assets/circle.svg.svelte'
  import CircleCheckSVG from '../assets/circle-check.svg.svelte'

  let {
    tags = [],
    selectedTags,
    onChange,
  }: {
    tags: string[]
    selectedTags?: string[]
    onChange?: (tags: string[]) => void
  } = $props()

  const isEditable = $derived(selectedTags !== undefined && onChange !== undefined)

  const handleTagToggle = (tag: string) => {
    if (!selectedTags || !onChange) return
    const newSelectedTags = selectedTags.includes(tag)
      ? selectedTags.filter(t => t !== tag)
      : [...selectedTags, tag]

    selectedTags = newSelectedTags
    onChange(newSelectedTags)
  }
</script>

{#if tags.length}
  <ul class="tags-list">
    {#each tags as tag}
      <li>
        {#if isEditable}
          {@const isSelected = selectedTags?.includes(tag) ?? false}
          <button
            type="button"
            class="tag"
            class:selected={isSelected}
            aria-pressed={isSelected}
            onclick={() => handleTagToggle(tag)}
          >
            {#if isSelected}
              <CircleCheckSVG />
            {:else}
              <CircleSVG />
            {/if}
            <span class="label">{tag}</span>
          </button>
        {:else}
          <span class="tag">
            <span class="label">{tag}</span>
          </span>
        {/if}
      </li>
    {/each}
  </ul>
{/if}

<style>
  .tags-list {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    list-style: none;
    margin: 0;
    padding: 0;
  }

  .label {
    margin-left: 0.25rem;
    white-space: nowrap;
  }

  .tag {
    border: 2px solid #d8e0ea;
    border-radius: 3px;
    color: var(--bs-primary);
    padding: 0.35rem 0.75rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    text-align: left;
    gap: 0.4rem;
  }

  button.tag {
    transition:
      background-color 0.1s ease,
      border-color 0.1s ease,
      color 0.1s ease;
  }

  button.tag:hover {
    border-color: #8eacd3;
    background: #eaf0f7;
  }

  button.tag.selected {
    border-color: var(--bs-primary);
    background: var(--bs-primary);
    color: white;
  }

  .tag :global(svg) {
    width: 1.25em;
    height: 1.25em;
    flex-shrink: 0;
  }
</style>
