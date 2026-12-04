<script lang="ts">
  import {
    libraryState,
    toggleCardSelection,
    selectRange,
    openRecording,
    saveAlias,
    moveRecordingToFolder,
    toggleRecordingTag,
    deleteRecording,
    retryRecording,
    type Recording,
  } from "$lib/library.svelte";
  import { foldersState, visibleFolders } from "$lib/folders.svelte";
  import { tagsState } from "$lib/tags.svelte";
  import { fmtDur } from "$lib/transcript.svelte";

  let { recording, index }: { recording: Recording; index: number } = $props();

  const isSelected = $derived(libraryState.selectedIds.has(recording.id));
  const folderName = $derived(recording.folder_id ? foldersState.folders.find((f) => f.id === recording.folder_id)?.name : "");
  const canRetry = $derived(["error", "interrupted", "cancelled"].includes(recording.status));
  const assignedTagIds = $derived(new Set(recording.tags.map((t) => t.id)));
  const recorded = $derived(new Date(recording.created_at * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short" }));

  const STATUS_TEXT: Record<string, string> = {
    error: "Failed",
    pending: "Waiting",
    queued: "Waiting",
    transcribing: "Transcribing",
    diarizing: "Finding speakers",
    cancelled: "Cancelled",
    interrupted: "Stopped before it finished",
  };
  const SOURCE_TEXT: Record<string, string> = { meeting: "Recorded call", url: "From a link" };

  const secondLine = $derived(
    [
      recording.status !== "done" ? STATUS_TEXT[recording.status] || recording.status : "",
      recording.status_detail && canRetry ? recording.status_detail : "",
      recording.source ? SOURCE_TEXT[recording.source] || "" : "",
      !libraryState.selectedFolderId && folderName ? folderName : "",
      recording.alias ? recording.filename : "",
    ]
      .filter(Boolean)
      .join(", "),
  );

  let menu = $state<"main" | "rename" | "folder" | "tags" | null>(null);
  let aliasDraft = $state("");

  function onRowClick(e: MouseEvent): void {
    if (e.shiftKey && libraryState.lastSelectedIdx !== null) {
      selectRange(libraryState.lastSelectedIdx, index);
      libraryState.lastSelectedIdx = index;
      return;
    }
    if (e.ctrlKey || e.metaKey) {
      toggleCardSelection(recording.id, !isSelected);
      return;
    }
    openRecording(recording);
  }

  function onDragStart(e: DragEvent): void {
    e.dataTransfer?.setData("text/plain", recording.id);
    if (e.dataTransfer) e.dataTransfer.effectAllowed = "move";
  }

  async function saveAliasClick(): Promise<void> {
    await saveAlias(recording.id, aliasDraft);
    menu = null;
  }

  function onDelete(): void {
    menu = null;
    if (window.confirm(`Delete "${recording.alias || recording.filename}" and its transcript? This can't be undone.`)) deleteRecording(recording.id);
  }
</script>

<div
  role="row"
  tabindex="-1"
  draggable="true"
  ondragstart={onDragStart}
  class="group relative grid grid-cols-[28px_minmax(0,1fr)_200px_72px_80px_40px] items-center gap-4 border-b border-border px-3 py-3.5 transition {isSelected ? 'bg-brand-muted' : 'hover:bg-surface-alt'}"
>
  <span role="cell">
    <input
      type="checkbox"
      checked={isSelected}
      aria-label="Select {recording.alias || recording.filename}"
      onchange={(e) => toggleCardSelection(recording.id, (e.target as HTMLInputElement).checked)}
      class="h-4 w-4 cursor-pointer accent-brand transition {libraryState.selectedIds.size ? '' : 'opacity-0 group-hover:opacity-100 focus:opacity-100'}"
    />
  </span>
  <span role="cell" class="min-w-0">
    <button type="button" onclick={onRowClick} class="flex w-full min-w-0 flex-col gap-0.5 text-left" title="Open transcript">
      <span class="truncate text-base font-medium">{recording.alias || recording.filename}</span>
      {#if secondLine}
        <span class="truncate text-sm {recording.status === 'error' ? 'text-danger' : 'text-ink-muted'}">{secondLine}</span>
      {/if}
    </button>
  </span>
  <span role="cell" class="flex flex-wrap gap-1.5">
    {#each recording.tags as tag (tag.id)}
      <span class="rounded-md px-2 py-0.5 text-[13px] {libraryState.selectedTagId === tag.id ? 'bg-brand-muted text-brand-hover' : 'bg-selected'}">#{tag.name}</span>
    {/each}
  </span>
  <span role="cell" class="text-right text-sm tabular-nums">{recording.duration ? fmtDur(recording.duration) : ""}</span>
  <span role="cell" class="text-right text-sm text-ink-muted">{recorded}</span>
  <span role="cell" class="relative">
    <button
      type="button"
      aria-label="More for {recording.alias || recording.filename}"
      aria-expanded={menu !== null}
      onclick={() => (menu = menu ? null : "main")}
      class="flex h-9 w-9 items-center justify-center rounded-lg text-ink-muted transition hover:bg-border hover:text-ink"
    >
      <svg class="h-5 w-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="5" cy="12" r="1.6" /><circle cx="12" cy="12" r="1.6" /><circle cx="19" cy="12" r="1.6" /></svg>
    </button>
    {#if menu}
      <div class="absolute top-full right-0 z-50 mt-1 w-64 rounded-xl border border-border bg-surface py-2 shadow-xl">
        {#if menu === "main"}
          <button type="button" class="block w-full px-4 py-2 text-left text-[15px] hover:bg-surface-alt" onclick={() => { aliasDraft = recording.alias || recording.filename; menu = "rename"; }}>Rename</button>
          <button type="button" class="block w-full px-4 py-2 text-left text-[15px] hover:bg-surface-alt" onclick={() => (menu = "folder")}>Move to folder</button>
          <button type="button" class="block w-full px-4 py-2 text-left text-[15px] hover:bg-surface-alt" onclick={() => (menu = "tags")}>Tags</button>
          {#if canRetry}
            <button type="button" class="block w-full px-4 py-2 text-left text-[15px] hover:bg-surface-alt" onclick={() => { menu = null; retryRecording(recording.id); }}>Transcribe again</button>
          {/if}
          <button type="button" class="block w-full px-4 py-2 text-left text-[15px] text-danger hover:bg-surface-alt" onclick={onDelete}>Delete</button>
        {:else if menu === "rename"}
          <form class="flex flex-col gap-2 px-3 py-1" onsubmit={(e) => { e.preventDefault(); saveAliasClick(); }}>
            <label class="text-sm text-ink-muted" for="alias-{recording.id}">Name</label>
            <!-- svelte-ignore a11y_autofocus -->
            <input id="alias-{recording.id}" bind:value={aliasDraft} autofocus class="h-10 rounded-lg border border-border-strong px-3 text-[15px] outline-none focus:border-brand" />
            <div class="flex justify-end gap-2">
              <button type="button" onclick={() => (menu = null)} class="h-9 rounded-lg px-3 text-sm text-ink-muted hover:bg-surface-alt">Cancel</button>
              <button type="submit" class="h-9 rounded-lg bg-brand px-3 text-sm text-white">Save</button>
            </div>
          </form>
        {:else if menu === "folder"}
          <div class="px-3 py-1">
            <label class="mb-1.5 block text-sm text-ink-muted" for="folder-{recording.id}">Folder</label>
            <select
              id="folder-{recording.id}"
              value={recording.folder_id || ""}
              onchange={(e) => {
                moveRecordingToFolder(recording.id, (e.target as HTMLSelectElement).value);
                menu = null;
              }}
              class="h-10 w-full rounded-lg border border-border-strong bg-surface px-2.5 text-[15px]"
            >
              <option value="">No folder</option>
              {#each visibleFolders() as f (f.id)}<option value={f.id}>{f.name}</option>{/each}
            </select>
          </div>
        {:else if menu === "tags"}
          {#each tagsState.tags as tag (tag.id)}
            <label class="flex cursor-pointer items-center gap-2.5 px-4 py-2 text-[15px] hover:bg-surface-alt">
              <input type="checkbox" checked={assignedTagIds.has(tag.id)} onchange={(e) => toggleRecordingTag(recording.id, tag.id, (e.target as HTMLInputElement).checked)} class="h-4 w-4 accent-brand" />
              #{tag.name}
            </label>
          {:else}
            <p class="px-4 py-2 text-sm text-ink-muted">No tags yet. Create them on the Tags page.</p>
          {/each}
        {/if}
      </div>
    {/if}
  </span>
</div>
{#if menu}
  <div role="presentation" class="fixed inset-0 z-40" onclick={() => (menu = null)}></div>
{/if}
