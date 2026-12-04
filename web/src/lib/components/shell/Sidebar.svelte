<script lang="ts">
  import { session, closeDrawer, viewport, switchTab, type TabName } from "$lib/session.svelte";
  import { versionState } from "$lib/version.svelte";
  import { toggleShortcutsOverlay, openHelpModal, fetchAndShowChangelog } from "$lib/modals.svelte";
  import { openCommandPalette } from "$lib/commandPalette.svelte";
  import { resetForNewTranscription } from "$lib/jobs.svelte";
  import { libraryState, moveRecordingToFolder } from "$lib/library.svelte";
  import { childrenOf, selectFolder } from "$lib/folders.svelte";
  import { tagsState, filterByTag } from "$lib/tags.svelte";
  import { transcriptState } from "$lib/transcript.svelte";
  import { openEntityDialog } from "$lib/entityDialog.svelte";
  import FolderTreeItem from "../library/FolderTreeItem.svelte";
  import RunningButton from "../widgets/RunningButton.svelte";

  const isMac = /mac|iphone|ipad/i.test(navigator.platform || navigator.userAgent);
  const rootFolders = $derived(childrenOf(null));
  const onLibrary = $derived(session.activeTab === "library");
  const openTitle = $derived(
    transcriptState.currentRecording?.alias || transcriptState.result?.filename || transcriptState.currentRecording?.filename || "Transcript",
  );
  let dragOverAll = $state(false);

  function navClass(active: boolean): string {
    return `flex h-10 w-full items-center justify-between gap-2 rounded-lg px-2.5 text-left text-[15px] transition ${
      active ? "bg-selected font-medium text-ink" : "text-ink hover:bg-surface-alt"
    }`;
  }

  function go(tab: TabName): void {
    switchTab(tab);
  }

  function newTranscription(): void {
    resetForNewTranscription();
    switchTab("transcribe");
  }

  function showAll(): void {
    libraryState.selectedTagId = null;
    selectFolder(null);
  }

  function pickTag(id: string): void {
    filterByTag(id);
    if (session.activeTab !== "library") switchTab("library");
  }

  function onDropAll(e: DragEvent): void {
    e.preventDefault();
    dragOverAll = false;
    const recId = e.dataTransfer?.getData("text/plain");
    if (recId) moveRecordingToFolder(recId, "");
  }
</script>

{#if viewport.mobile && session.drawerOpen}
  <div id="sidebar-backdrop" role="presentation" class="fixed inset-0 z-40 bg-ink/30" onclick={closeDrawer}></div>
{/if}

<nav
  id="sidebar"
  aria-label="Main"
  class="flex h-full w-64 shrink-0 flex-col gap-6 overflow-y-auto [&>*]:shrink-0 border-r border-border bg-canvas px-4 py-6 {session.drawerOpen
    ? ''
    : 'hidden'} {viewport.mobile ? 'fixed inset-y-0 left-0 z-50 shadow-xl' : ''}"
>
  <div class="flex items-center gap-2.5 px-2">
    <img src="/logo.svg" alt="" class="h-6 w-6" />
    <span class="text-[17px] font-bold tracking-tight">AmicoScript</span>
  </div>

  <button
    type="button"
    id="new-transcription-btn"
    onclick={newTranscription}
    class="flex h-11 items-center justify-center gap-2 rounded-xl bg-ink text-[15px] font-medium text-white transition hover:bg-ink/90"
  >
    <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
    New transcription
  </button>

  <div class="flex flex-col gap-0.5">
    <button type="button" id="rail-btn-transcribe" class={navClass(session.activeTab === "transcribe")} aria-current={session.activeTab === "transcribe" ? "page" : undefined} onclick={() => go("transcribe")}>
      Transcribe
    </button>
    {#if session.transcriptEnabled}
      <button type="button" id="rail-btn-transcript" class={navClass(session.activeTab === "transcript")} aria-current={session.activeTab === "transcript" ? "page" : undefined} onclick={() => go("transcript")}>
        <span class="min-w-0 truncate">{openTitle}</span>
      </button>
    {/if}
    <button
      type="button"
      id="rail-btn-library"
      class="{navClass(onLibrary && !libraryState.selectedFolderId && !libraryState.selectedTagId)} {dragOverAll ? 'ring-2 ring-brand' : ''}"
      aria-current={onLibrary ? "page" : undefined}
      onclick={showAll}
      ondragover={(e) => {
        e.preventDefault();
        dragOverAll = true;
      }}
      ondragleave={() => (dragOverAll = false)}
      ondrop={onDropAll}
    >
      Library
    </button>
  </div>

  <div class="flex flex-col gap-0.5">
    <div class="mb-1 flex items-center justify-between px-2.5">
      <span class="text-[13px] text-ink-muted">Folders</span>
      <button
        type="button"
        aria-label="New folder"
        title="New folder"
        onclick={() => openEntityDialog("folder", null, libraryState.selectedFolderId)}
        class="flex h-7 w-7 items-center justify-center rounded-md text-ink-muted transition hover:bg-surface-alt hover:text-ink"
      >
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
      </button>
    </div>
    {#if rootFolders.length}
      <div role="tree" aria-label="Folders" class="flex flex-col gap-0.5">
        {#each rootFolders as folder (folder.id)}
          <FolderTreeItem {folder} />
        {/each}
      </div>
    {:else}
      <p class="px-2.5 text-[13px] leading-snug text-ink-muted">Group recordings by project. Use + to add a folder.</p>
    {/if}
  </div>

  <div class="flex flex-col gap-0.5">
    <div class="mb-1 flex items-center justify-between px-2.5">
      <span class="text-[13px] text-ink-muted">Tags</span>
      <button type="button" onclick={() => go("tags")} class="h-7 rounded-md px-1.5 text-[13px] text-brand transition hover:bg-surface-alt">Manage</button>
    </div>
    {#each tagsState.tags as tag (tag.id)}
      {@const active = onLibrary && libraryState.selectedTagId === tag.id}
      <button type="button" aria-pressed={active} onclick={() => pickTag(tag.id)} class="{navClass(active)} h-9">
        <span class="flex min-w-0 items-center gap-2"><span aria-hidden="true" class="text-ink-muted">#</span><span class="truncate">{tag.name}</span></span>
        {#if typeof tag.count !== "undefined"}<span class="text-[13px] font-normal text-ink-muted">{tag.count}</span>{/if}
      </button>
    {:else}
      <p class="px-2.5 text-[13px] leading-snug text-ink-muted">No tags yet.</p>
    {/each}
  </div>

  <div class="flex-1"></div>

  <div class="flex flex-col gap-3">
    <RunningButton />
    <p class="flex gap-2 px-2.5 text-[13px] leading-snug text-ink-muted">
      <svg class="mt-px h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>
      Audio and transcripts stay on this computer.
    </p>
    <div class="flex flex-col gap-0.5">
      <button type="button" onclick={() => openCommandPalette()} class="{navClass(false)} h-9">
        Search
        <kbd class="font-sans text-[12px] text-ink-muted">{isMac ? "⌘K" : "Ctrl K"}</kbd>
      </button>
      <button type="button" id="rail-btn-settings" class="{navClass(session.activeTab === 'settings')} h-9" aria-current={session.activeTab === "settings" ? "page" : undefined} onclick={() => go("settings")}>
        Settings
      </button>
    </div>
    <div class="flex flex-wrap gap-x-3 gap-y-1 px-2.5 text-[12px] text-ink-muted">
      <span id="app-version">v{versionState.version || "—"}</span>
      <button id="help-view-btn" type="button" onclick={openHelpModal} class="hover:text-ink">Help</button>
      <button id="changelog-view-btn" type="button" onclick={() => fetchAndShowChangelog()} class="hover:text-ink">What's new</button>
      <button id="shortcuts-view-btn" type="button" onclick={() => toggleShortcutsOverlay(true)} class="hover:text-ink">Shortcuts</button>
      <a id="github-link" href={versionState.githubUrl} target="_blank" rel="noopener" class="hover:text-ink">GitHub</a>
      <a href="https://github.com/sim186/AmicoScript/issues/new/choose" target="_blank" rel="noopener" class="hover:text-ink">Feedback</a>
    </div>
  </div>
</nav>
