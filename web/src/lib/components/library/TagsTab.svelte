<script lang="ts">
  import { onMount } from "svelte";
  import { tagsState, fetchTags, createTag, updateTag, deleteTag, filterByTag, type Tag } from "$lib/tags.svelte";
  import { libraryState } from "$lib/library.svelte";
  import { switchTab } from "$lib/session.svelte";
  import { PALETTE } from "$lib/palette";

  let newName = $state("");
  let editingId = $state<string | null>(null);
  let draft = $state("");

  onMount(() => {
    fetchTags({ allFolders: true });
  });

  async function onCreate(e: SubmitEvent): Promise<void> {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    tagsState.errorMessage = "";
    try {
      await createTag(name, PALETTE[tagsState.tags.length % PALETTE.length]);
      newName = "";
      fetchTags({ allFolders: true });
    } catch {
      /* the store shows the error */
    }
  }

  function startRename(tag: Tag): void {
    editingId = tag.id;
    draft = tag.name;
  }

  async function saveRename(tag: Tag): Promise<void> {
    const name = draft.trim();
    if (!name || name === tag.name) {
      editingId = null;
      return;
    }
    try {
      await updateTag(tag.id, name, tag.color_code);
      editingId = null;
      fetchTags({ allFolders: true });
    } catch {
      /* the store shows the error */
    }
  }

  async function onDelete(tag: Tag): Promise<void> {
    if (!window.confirm(`Delete the tag "${tag.name}"? Recordings keep everything else; only the tag is removed.`)) return;
    await deleteTag(tag);
    fetchTags({ allFolders: true });
  }

  function showRecordings(tag: Tag): void {
    libraryState.selectedTagId = null;
    filterByTag(tag.id);
    switchTab("library");
  }

  function usage(tag: Tag): string {
    if (typeof tag.count === "undefined") return "";
    if (!tag.count) return "Not on any recording yet";
    return `${tag.count} recording${tag.count === 1 ? "" : "s"}`;
  }
</script>

<div id="tab-tags" class="flex-1 overflow-y-auto" role="tabpanel">
  <div class="mx-auto flex max-w-[760px] flex-col gap-7 px-5 pt-12 pb-24 md:px-10">
    <header class="flex flex-col gap-2">
      <button type="button" onclick={() => switchTab("library")} class="self-start text-sm text-ink-muted transition hover:text-ink">Library</button>
      <h1 class="text-[32px] leading-tight font-bold tracking-tight">Tags</h1>
      <p class="max-w-[56ch] text-[15px] leading-relaxed text-ink-muted">
        Renaming or deleting a tag changes it on every recording. To tag one recording, open its transcript and use Add tag under the title.
      </p>
    </header>

    <form onsubmit={onCreate} class="flex flex-wrap gap-2">
      <label class="flex h-11 max-w-[380px] flex-[1_1_260px] items-center rounded-xl border border-border-strong bg-surface px-3.5 focus-within:border-brand">
        <span class="sr-only">New tag name</span>
        <input bind:value={newName} placeholder="New tag name" class="min-w-0 flex-1 bg-transparent text-[15px] outline-none placeholder:text-ink-muted" />
      </label>
      <button type="submit" class="h-11 rounded-xl bg-ink px-4 text-[15px] text-white transition hover:bg-ink/90">Create tag</button>
    </form>

    {#if tagsState.errorMessage}
      <div role="alert" class="rounded-xl bg-danger-muted px-4 py-3 text-[15px] text-danger">{tagsState.errorMessage}</div>
    {/if}

    {#if tagsState.tags.length}
      <section aria-label="All tags" class="flex flex-col rounded-2xl border border-border bg-surface px-5 py-1">
        {#each tagsState.tags as tag (tag.id)}
          <div class="flex min-h-[44px] flex-wrap items-center gap-x-4 gap-y-2 border-t border-border py-3.5 first:border-t-0">
            {#if editingId === tag.id}
              <form
                class="flex flex-[1_1_100%] flex-wrap items-center gap-2"
                onsubmit={(e) => {
                  e.preventDefault();
                  saveRename(tag);
                }}
              >
                <label class="flex h-10 flex-[1_1_220px] items-center rounded-lg border-2 border-brand px-3">
                  <span class="sr-only">Tag name</span>
                  <!-- svelte-ignore a11y_autofocus -->
                  <input bind:value={draft} autofocus onkeydown={(e) => e.key === "Escape" && (editingId = null)} class="min-w-0 flex-1 bg-transparent text-[15px] outline-none" />
                </label>
                <button type="submit" class="h-10 rounded-lg bg-brand px-4 text-sm text-white">Save</button>
                <button type="button" onclick={() => (editingId = null)} class="h-10 rounded-lg px-3 text-sm text-ink-muted hover:bg-surface-alt">Cancel</button>
              </form>
            {:else}
              <button type="button" onclick={() => showRecordings(tag)} class="flex min-w-0 flex-[1_1_220px] flex-col gap-0.5 text-left" title="Show recordings with this tag">
                <span class="text-base font-medium"><span aria-hidden="true" class="font-normal text-ink-muted">#</span>{tag.name}</span>
                <span class="text-sm text-ink-muted">{usage(tag)}</span>
              </button>
              <button type="button" onclick={() => startRename(tag)} class="h-9 rounded-lg border border-border-strong bg-surface px-3 text-sm transition hover:bg-surface-alt">Rename</button>
              <button type="button" onclick={() => onDelete(tag)} class="h-9 rounded-lg px-3 text-sm text-danger transition hover:bg-danger-muted">Delete</button>
            {/if}
          </div>
        {/each}
      </section>
    {:else}
      <p class="text-[15px] text-ink-muted">No tags yet. Create one above, or add one from any transcript.</p>
    {/if}
  </div>
</div>
