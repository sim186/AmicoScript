<script lang="ts">
  import { libraryState } from "$lib/library.svelte";
  import { childrenOf, selectFolder, deleteFolder, type Folder } from "$lib/folders.svelte";
  import { moveRecordingToFolder } from "$lib/library.svelte";
  import { openEntityDialog } from "$lib/entityDialog.svelte";
  import FolderTreeItem from "./FolderTreeItem.svelte";

  let { folder }: { folder: Folder } = $props();

  let expanded = $state(true);
  let dragOver = $state(false);
  let menuOpen = $state(false);

  const children = $derived(childrenOf(folder.id));
  const isActive = $derived(libraryState.selectedFolderId === folder.id);

  function onDrop(e: DragEvent): void {
    e.preventDefault();
    dragOver = false;
    const recId = e.dataTransfer?.getData("text/plain");
    if (recId) moveRecordingToFolder(recId, folder.id);
  }

  function onDelete(): void {
    if (window.confirm(`Delete the folder "${folder.name}"? Its recordings stay in the Library, without a folder.`)) deleteFolder(folder.id);
  }
</script>

<div>
  <div
    role="treeitem"
    aria-selected={isActive}
    tabindex="0"
    title="Double-click to rename. Right-click for more."
    class="flex h-9 cursor-pointer select-none items-center gap-1.5 rounded-lg px-2.5 text-[15px] transition {isActive
      ? 'bg-selected font-medium text-ink'
      : 'text-ink hover:bg-surface-alt'} {dragOver ? 'ring-2 ring-brand' : ''}"
    onclick={() => selectFolder(folder.id)}
    onkeydown={(e) => e.key === "Enter" && selectFolder(folder.id)}
    ondblclick={(e) => {
      e.stopPropagation();
      openEntityDialog("folder", folder);
    }}
    oncontextmenu={(e) => {
      e.preventDefault();
      menuOpen = true;
    }}
    ondragover={(e) => {
      e.preventDefault();
      dragOver = true;
    }}
    ondragleave={() => (dragOver = false)}
    ondrop={onDrop}
  >
    {#if children.length}
      <button
        type="button"
        onclick={(e) => {
          e.stopPropagation();
          expanded = !expanded;
        }}
        class="-ml-1 flex h-5 w-5 shrink-0 items-center justify-center rounded text-ink-muted transition hover:text-ink"
        style="transform: rotate({expanded ? 90 : 0}deg)"
        aria-label={expanded ? "Collapse" : "Expand"}
      >
        <svg class="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" /></svg>
      </button>
    {/if}
    <span class="min-w-0 flex-1 truncate">{folder.name}</span>
    {#if typeof folder.count !== "undefined"}<span class="text-[13px] font-normal text-ink-muted">{folder.count}</span>{/if}
  </div>

  {#if menuOpen}
    <div role="presentation" class="fixed inset-0 z-40" onclick={() => (menuOpen = false)}></div>
    <div class="relative z-50 mt-1 ml-4 w-44 rounded-xl border border-border bg-surface py-1 text-sm shadow-lg">
      <button
        class="block w-full px-4 py-2 text-left hover:bg-surface-alt"
        onclick={() => {
          menuOpen = false;
          openEntityDialog("folder", folder);
        }}
      >
        Rename
      </button>
      <button
        class="block w-full px-4 py-2 text-left hover:bg-surface-alt"
        onclick={() => {
          menuOpen = false;
          openEntityDialog("folder", null, folder.id);
        }}
      >
        New folder inside
      </button>
      <button
        class="block w-full px-4 py-2 text-left text-danger hover:bg-surface-alt"
        onclick={() => {
          menuOpen = false;
          onDelete();
        }}
      >
        Delete
      </button>
    </div>
  {/if}

  {#if children.length && expanded}
    <div class="flex flex-col gap-0.5 pl-4">
      {#each children as child (child.id)}
        <FolderTreeItem folder={child} />
      {/each}
    </div>
  {/if}
</div>
