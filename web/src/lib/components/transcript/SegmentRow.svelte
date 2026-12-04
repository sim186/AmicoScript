<script lang="ts">
  import {
    transcriptState,
    toggleSegmentSelection,
    saveSegmentEdit,
    resetSegment,
    translateSegment,
    fmtDur,
    speakerTextColor,
    type TranscriptSegment,
  } from "$lib/transcript.svelte";
  import { seekToSegment } from "$lib/waveform.svelte";

  let {
    segment,
    query,
    showActions,
    showSpeaker = true,
    onRenameSpeaker,
  }: {
    segment: TranscriptSegment;
    query: string;
    showActions: boolean;
    showSpeaker?: boolean;
    onRenameSpeaker: (name: string) => void;
  } = $props();

  const anySelected = $derived(transcriptState.selectedSegmentIds.size > 0);

  let editing = $state(false);
  let draft = $state("");
  let translating = $state(false);
  let rowEl: HTMLDivElement | undefined;

  const isActive = $derived(transcriptState.currentSegmentId === segment.id);
  const isSelected = $derived(transcriptState.selectedSegmentIds.has(segment.id));

  $effect(() => {
    if (isActive && rowEl) rowEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });

  function escapeHtml(s: string): string {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function highlighted(text: string): string {
    if (!query) return escapeHtml(text);
    const eq = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return escapeHtml(text).replace(new RegExp(eq, "gi"), (m) => `<mark>${m}</mark>`);
  }

  function startEdit(): void {
    draft = segment.text;
    editing = true;
  }
  function cancelEdit(): void {
    editing = false;
  }
  async function commitEdit(): Promise<void> {
    await saveSegmentEdit(segment.id, draft);
    editing = false;
  }
  function onEditKeydown(e: KeyboardEvent): void {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      commitEdit();
    } else if (e.key === "Escape") {
      e.preventDefault();
      cancelEdit();
    }
  }
  async function onTranslateClick(): Promise<void> {
    translating = true;
    await translateSegment(segment.id);
    translating = false;
  }
  function onRowClick(): void {
    if (!editing) seekToSegment(segment.start);
  }
</script>

<div
  bind:this={rowEl}
  role="listitem"
  aria-current={isActive ? "true" : undefined}
  class="group relative grid grid-cols-[64px_minmax(0,1fr)] gap-5 rounded-xl px-4 py-3.5 transition {isActive
    ? 'bg-brand-muted'
    : isSelected
      ? 'bg-selected'
      : 'hover:bg-surface-alt/70'}"
>
  <div class="flex flex-col items-start gap-2 pt-[3px]">
    <button
      type="button"
      onclick={onRowClick}
      aria-label="Play from {fmtDur(segment.start)}"
      class="text-left text-sm tabular-nums {isActive ? 'font-bold text-brand' : 'text-ink-muted hover:text-ink'}"
    >
      {fmtDur(segment.start)}
    </button>
    {#if showActions}
      <input
        type="checkbox"
        checked={isSelected}
        aria-label="Select line at {fmtDur(segment.start)}"
        onclick={(e) => toggleSegmentSelection(segment.id, e.shiftKey)}
        class="h-4 w-4 cursor-pointer accent-brand transition {anySelected || isSelected ? '' : 'opacity-0 group-hover:opacity-100 focus:opacity-100'}"
      />
    {/if}
  </div>

  <div class="flex min-w-0 flex-col gap-1">
    {#if segment.speaker && showSpeaker}
        <button
          type="button"
          onclick={() => onRenameSpeaker(segment.speaker!)}
          title="Rename speaker"
          class="text-sm font-bold hover:underline"
          style="color: {speakerTextColor(segment.speaker)}"
        >
          {segment.speaker}
        </button>
      {/if}
      {#if showActions && !editing}
        <div class="absolute top-2 right-2 flex items-center rounded-lg bg-surface/90 opacity-0 transition group-hover:opacity-100 focus-within:opacity-100">
          {#if translating}
            <span class="px-2 text-[13px] text-ink-muted">Translating</span>
          {:else if segment.edited}
            <button type="button" title="Undo my edits" aria-label="Undo my edits" onclick={() => resetSegment(segment.id)} class="flex h-8 w-8 items-center justify-center rounded-md text-ink-muted transition hover:bg-surface-alt hover:text-ink">
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 14 4 9l5-5" /><path d="M4 9h11a5 5 0 0 1 0 10h-3" /></svg>
            </button>
          {:else}
            <button type="button" title="Translate this line" aria-label="Translate this line" onclick={onTranslateClick} class="flex h-8 w-8 items-center justify-center rounded-md text-ink-muted transition hover:bg-surface-alt hover:text-ink">
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 5h12M9 3v2m1 9.5A18 18 0 0 1 6.4 9m6.1 9h7M11 21l5-10 5 10M12.75 5C11.78 10.77 8.07 15.61 3 18.13" /></svg>
            </button>
          {/if}
          <button type="button" title="Edit this line" aria-label="Edit this line" onclick={startEdit} class="flex h-8 w-8 items-center justify-center rounded-md text-ink-muted transition hover:bg-surface-alt hover:text-ink">
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16.86 3.49a2.25 2.25 0 1 1 3.18 3.18L7.5 19.21l-4 1 1-4z" /></svg>
          </button>
        </div>
      {/if}
    {#if editing}
      <label class="sr-only" for="seg-edit-{segment.id}">Line text</label>
      <textarea
        id="seg-edit-{segment.id}"
        bind:value={draft}
        onkeydown={onEditKeydown}
        rows="3"
        class="w-full rounded-lg border-2 border-brand bg-surface px-3 py-2 font-serif text-[18px] leading-relaxed outline-none"
      ></textarea>
      <div class="flex items-center justify-end gap-2">
        <span class="mr-auto text-[13px] text-ink-muted">Ctrl+Enter saves, Esc cancels</span>
        <button type="button" onclick={cancelEdit} class="h-9 rounded-lg px-3 text-sm text-ink-muted hover:bg-surface-alt">Cancel</button>
        <button type="button" onclick={commitEdit} class="h-9 rounded-lg bg-brand px-4 text-sm text-white hover:bg-brand-hover">Save</button>
      </div>
    {:else}
      <p class="max-w-[66ch] font-serif text-[18px] leading-[1.65]" ondblclick={() => showActions && startEdit()}>{@html highlighted(segment.text)}</p>
      {#if segment.translation}
        <p class="max-w-[66ch] font-serif text-[16px] leading-[1.6] text-ink-muted italic">{segment.translation}</p>
      {/if}
      {#if segment.edited}<span class="text-[12px] text-warning">Edited</span>{/if}
    {/if}
  </div>
</div>
