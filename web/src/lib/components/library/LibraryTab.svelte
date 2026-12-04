<script lang="ts">
  import { onMount } from "svelte";
  import {
    libraryState,
    fetchLibrary,
    toggleSelectAll,
    bulkDelete,
    bulkMoveToFolder,
    bulkAssignTag,
    bulkExport,
    openRecording,
    showSearchResultsInLibrary,
  } from "$lib/library.svelte";
  import { visibleFolders } from "$lib/folders.svelte";
  import { tagsState, clearTagFilter } from "$lib/tags.svelte";
  import { paletteState } from "$lib/commandPalette.svelte";
  import RecordingRow from "./RecordingRow.svelte";

  const EXPORT_FORMATS: [string, string][] = [
    ["txt", "Plain text (.txt)"],
    ["md", "Markdown (.md)"],
    ["srt", "Subtitles (.srt)"],
    ["vtt", "Web subtitles (.vtt)"],
    ["csv", "Spreadsheet (.csv)"],
    ["json", "Data (.json)"],
  ];

  let searchDraft = $state("");

  function onSearch(e: SubmitEvent): void {
    e.preventDefault();
    showSearchResultsInLibrary(searchDraft.trim());
  }

  let bulkPopover = $state<"folder" | "tags" | "export" | null>(null);
  let wikilinks = $state(false);
  let selectAllEl: HTMLInputElement | undefined = $state();

  const selectedCount = $derived(libraryState.selectedIds.size);
  const total = $derived(libraryState.recordings.length);
  const selectedTag = $derived(libraryState.selectedTagId ? tagsState.tags.find((t) => t.id === libraryState.selectedTagId) : null);
  const folderOptions = $derived(visibleFolders());
  const selectedRecs = $derived(libraryState.recordings.filter((r) => libraryState.selectedIds.has(r.id)));

  $effect(() => {
    if (selectAllEl) selectAllEl.indeterminate = selectedCount > 0 && selectedCount < total;
  });

  /** How many of the selected recordings already carry this tag: none, some or all. */
  function tagCoverage(tagId: string): "none" | "some" | "all" {
    const n = selectedRecs.filter((r) => r.tags.some((t) => t.id === tagId)).length;
    return n === 0 ? "none" : n === selectedRecs.length ? "all" : "some";
  }

  onMount(() => {
    fetchLibrary();
  });

  $effect(() => {
    const pendingId = paletteState.pendingRecordingId;
    const pendingQuery = paletteState.pendingSearchQuery;
    if (pendingId) {
      paletteState.pendingRecordingId = null;
      (async () => {
        let rec = libraryState.recordings.find((r) => r.id === pendingId);
        if (!rec) {
          const res = await fetch(`/api/recordings/${pendingId}`);
          rec = res.ok ? await res.json() : undefined;
        }
        if (rec) openRecording(rec);
      })();
    } else if (pendingQuery) {
      paletteState.pendingSearchQuery = null;
      showSearchResultsInLibrary(pendingQuery);
    }
  });
</script>

<div id="tab-library" class="flex-1 overflow-y-auto" role="tabpanel">
  <div class="mx-auto flex max-w-[1040px] flex-col gap-6 px-5 pt-12 pb-24 md:px-10">
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div class="flex min-w-0 flex-col gap-2">
        <h1 class="text-[32px] leading-tight font-bold tracking-tight break-words">{libraryState.headerLabel}</h1>
        {#if selectedTag}
          <p class="flex flex-wrap items-center gap-2.5 text-sm text-ink-muted">
            Only recordings tagged <strong class="font-medium text-ink">#{selectedTag.name}</strong>
            <button type="button" onclick={clearTagFilter} class="h-7 rounded-md bg-selected px-2 text-[13px] text-ink hover:bg-border">Show all</button>
          </p>
        {/if}
      </div>
      <form onsubmit={onSearch} class="flex h-11 flex-[0_1_360px] items-center gap-2 rounded-xl border border-border-strong bg-surface px-3.5 focus-within:border-brand">
        <svg class="h-4 w-4 text-ink-muted" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6" /><path d="M20 20l-4.5-4.5" /></svg>
        <label class="sr-only" for="library-search">Search every transcript</label>
        <input id="library-search" type="search" bind:value={searchDraft} placeholder="Search every transcript" class="min-w-0 flex-1 bg-transparent text-[15px] outline-none placeholder:text-ink-muted" />
      </form>
    </header>

    {#if libraryState.errorMessage}
      <div role="alert" class="rounded-xl bg-danger-muted px-4 py-3 text-[15px] text-danger">{libraryState.errorMessage}</div>
    {/if}

    {#if selectedCount > 0}
      <div class="relative flex flex-wrap items-center gap-2 rounded-xl border border-brand bg-brand-muted px-3 py-2">
        <span class="px-1 text-[15px] font-medium">{selectedCount} selected</span>
        <div class="relative">
          <button type="button" onclick={() => (bulkPopover = bulkPopover === "folder" ? null : "folder")} class="h-9 rounded-lg border border-border-strong bg-surface px-3 text-sm transition hover:bg-surface-alt">Move</button>
          {#if bulkPopover === "folder"}
            <div class="absolute top-full left-0 z-50 mt-1 w-60 rounded-xl border border-border bg-surface p-3 shadow-xl">
              <label class="mb-1.5 block text-sm text-ink-muted" for="bulk-folder">Move to folder</label>
              <select
                id="bulk-folder"
                onchange={(e) => {
                  bulkMoveToFolder((e.target as HTMLSelectElement).value);
                  bulkPopover = null;
                }}
                class="h-10 w-full rounded-lg border border-border-strong bg-surface px-2.5 text-[15px]"
              >
                <option value="">No folder</option>
                {#each folderOptions as f (f.id)}<option value={f.id}>{f.name}</option>{/each}
              </select>
            </div>
          {/if}
        </div>
        <div class="relative">
          <button type="button" onclick={() => (bulkPopover = bulkPopover === "tags" ? null : "tags")} class="h-9 rounded-lg border border-border-strong bg-surface px-3 text-sm transition hover:bg-surface-alt">Tags</button>
          {#if bulkPopover === "tags"}
            <div class="absolute top-full left-0 z-50 mt-1 w-64 rounded-xl border border-border bg-surface py-2 shadow-xl">
              <p class="px-4 pb-1 text-sm text-ink-muted">Add to or remove from all selected</p>
              {#each tagsState.tags as tag (tag.id)}
                {@const cov = tagCoverage(tag.id)}
                <button type="button" onclick={() => bulkAssignTag(tag.id)} class="flex w-full items-center justify-between gap-2 px-4 py-2 text-left text-[15px] hover:bg-surface-alt">
                  #{tag.name}
                  <span class="text-[13px] text-ink-muted">{cov === "all" ? "On all" : cov === "some" ? "On some" : ""}</span>
                </button>
              {:else}
                <p class="px-4 py-2 text-sm text-ink-muted">No tags yet. Create them on the Tags page.</p>
              {/each}
            </div>
          {/if}
        </div>
        <div class="relative">
          <button type="button" onclick={() => (bulkPopover = bulkPopover === "export" ? null : "export")} class="h-9 rounded-lg border border-border-strong bg-surface px-3 text-sm transition hover:bg-surface-alt">Export</button>
          {#if bulkPopover === "export"}
            <div class="absolute top-full left-0 z-50 mt-1 w-64 rounded-xl border border-border bg-surface py-2 shadow-xl">
              {#each EXPORT_FORMATS as [fmt, label] (fmt)}
                <button
                  type="button"
                  onclick={() => {
                    bulkExport(fmt, wikilinks);
                    bulkPopover = null;
                  }}
                  class="block w-full px-4 py-2 text-left text-[15px] hover:bg-surface-alt">{label}</button
                >
              {/each}
              <label class="mt-1 flex items-center gap-2 border-t border-border px-4 pt-3 pb-1 text-sm text-ink-muted">
                <input type="checkbox" bind:checked={wikilinks} class="h-4 w-4 accent-brand" />
                Speaker names as Obsidian links
              </label>
            </div>
          {/if}
        </div>
        <button
          type="button"
          onclick={() => {
            if (window.confirm(`Delete ${selectedCount} recording${selectedCount > 1 ? "s" : ""} and their transcripts? This can't be undone.`)) bulkDelete();
          }}
          class="h-9 rounded-lg px-3 text-sm text-danger transition hover:bg-danger-muted">Delete</button
        >
        <button type="button" onclick={() => toggleSelectAll(false)} class="ml-auto h-9 rounded-lg px-3 text-sm text-ink-muted hover:bg-surface">Clear selection</button>
      </div>
    {/if}

    {#if bulkPopover}
      <div role="presentation" class="fixed inset-0 z-40" onclick={() => (bulkPopover = null)}></div>
    {/if}

    {#if !libraryState.recordings.length}
      <div class="flex flex-col items-start gap-3 py-12">
        <p class="text-lg font-medium">{selectedTag || libraryState.selectedFolderId ? "Nothing here yet" : "No recordings yet"}</p>
        <p class="text-[15px] text-ink-muted">
          {selectedTag || libraryState.selectedFolderId ? "Move or tag recordings to see them here." : "Finished transcriptions are kept here, on this computer."}
        </p>
      </div>
    {:else}
      <div class="overflow-x-auto">
        <div role="table" aria-label="Recordings" class="min-w-[680px]">
          <div role="row" class="grid grid-cols-[28px_minmax(0,1fr)_200px_72px_80px_40px] items-center gap-4 border-b border-border px-3 pb-2.5 text-[13px] text-ink-muted">
            <span role="columnheader">
              <input
                bind:this={selectAllEl}
                type="checkbox"
                aria-label="Select all"
                checked={total > 0 && selectedCount === total}
                onchange={(e) => toggleSelectAll((e.target as HTMLInputElement).checked)}
                class="h-4 w-4 cursor-pointer accent-brand"
              />
            </span>
            <span role="columnheader">
              <button
                type="button"
                onclick={() => {
                  libraryState.sort = "filename";
                  libraryState.order = libraryState.order === "asc" ? "desc" : "asc";
                  fetchLibrary();
                }}
                class="hover:text-ink">Recording{libraryState.sort === "filename" ? (libraryState.order === "asc" ? " ↑" : " ↓") : ""}</button
              >
            </span>
            <span role="columnheader">Tags</span>
            <span role="columnheader" class="text-right">
              <button
                type="button"
                onclick={() => {
                  libraryState.sort = "duration";
                  libraryState.order = libraryState.order === "desc" ? "asc" : "desc";
                  fetchLibrary();
                }}
                class="hover:text-ink">Length{libraryState.sort === "duration" ? (libraryState.order === "asc" ? " ↑" : " ↓") : ""}</button
              >
            </span>
            <span role="columnheader" class="text-right">
              <button
                type="button"
                onclick={() => {
                  libraryState.sort = "created_at";
                  libraryState.order = libraryState.order === "desc" ? "asc" : "desc";
                  fetchLibrary();
                }}
                class="hover:text-ink">Recorded{libraryState.sort === "created_at" ? (libraryState.order === "asc" ? " ↑" : " ↓") : ""}</button
              >
            </span>
            <span role="columnheader"><span class="sr-only">Actions</span></span>
          </div>
          {#each libraryState.recordings as recording, index (recording.id)}
            <RecordingRow {recording} {index} />
          {/each}
        </div>
      </div>
    {/if}
  </div>
</div>
