<script lang="ts">
  import { jobState, cancelJob } from "$lib/jobs.svelte";
  import { switchTab } from "$lib/session.svelte";
  import {
    transcriptState,
    setSearchQuery,
    clearSegmentSelection,
    assignSpeakerToSelected,
    selectAllVisible,
    renameSpeaker,
  } from "$lib/transcript.svelte";
  import SegmentList from "./SegmentList.svelte";
  import TranscriptHeader from "./TranscriptHeader.svelte";
  import TranscriptPlayer from "./TranscriptPlayer.svelte";

  const liveAsSegments = $derived(jobState.liveSegments.map((s) => ({ ...s, speaker: null })));
  const livePct = $derived(Math.round(jobState.jobProgress * 100));

  let assignInput = $state("");

  const selectionCount = $derived(transcriptState.selectedSegmentIds.size);
  const filtering = $derived(!!transcriptState.searchQuery || !!transcriptState.activeSpeakerFilter);

  function onRenameSpeaker(oldName: string): void {
    const next = window.prompt(`New name for "${oldName}":`, oldName);
    if (next && next.trim() && next !== oldName) renameSpeaker(oldName, next.trim());
  }

  async function onAssign(e: SubmitEvent): Promise<void> {
    e.preventDefault();
    if (!assignInput.trim()) return;
    await assignSpeakerToSelected(assignInput.trim());
    assignInput = "";
  }
</script>

<div id="tab-transcript" class="flex-1 overflow-y-auto" role="tabpanel">
  <div class="mx-auto flex max-w-[920px] flex-col gap-7 px-5 pt-8 pb-24 md:px-10">
    {#if transcriptState.result}
      <TranscriptHeader />

      {#if transcriptState.audioUrl}
        <TranscriptPlayer />
      {/if}

      {#if transcriptState.errorMessage}
        <div role="alert" class="rounded-xl bg-danger-muted px-4 py-3 text-[15px] text-danger">{transcriptState.errorMessage}</div>
      {/if}

      {#if selectionCount > 0}
        <form onsubmit={onAssign} class="flex flex-wrap items-center gap-2 rounded-xl border border-brand bg-brand-muted px-3 py-2">
          <span class="px-1 text-[15px] font-medium">{selectionCount} selected</span>
          <label class="sr-only" for="assign-speaker-input">Speaker name</label>
          <input
            id="assign-speaker-input"
            type="text"
            bind:value={assignInput}
            placeholder="Who is speaking?"
            list="speaker-suggestions"
            class="h-9 min-w-0 flex-1 rounded-lg border border-border-strong bg-surface px-3 text-[15px] outline-none focus:border-brand"
          />
          <datalist id="speaker-suggestions">
            {#each transcriptState.result?.speakers || [] as s (s)}<option value={s}></option>{/each}
          </datalist>
          <button type="submit" class="h-9 rounded-lg bg-brand px-3 text-sm text-white hover:bg-brand-hover">Set speaker</button>
          <button type="button" onclick={() => selectAllVisible(true)} class="h-9 rounded-lg px-3 text-sm hover:bg-surface">Select all</button>
          <button type="button" onclick={clearSegmentSelection} class="h-9 rounded-lg px-3 text-sm text-ink-muted hover:bg-surface">Clear</button>
        </form>
      {:else}
        <div class="flex flex-wrap items-center justify-between gap-3">
          <label class="flex h-11 max-w-[420px] flex-[1_1_280px] items-center gap-2 rounded-xl border border-border-strong bg-surface px-3.5 focus-within:border-brand">
            <svg class="h-4 w-4 text-ink-muted" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6" /><path d="M20 20l-4.5-4.5" /></svg>
            <span class="sr-only">Search this transcript</span>
            <input
              type="search"
              value={transcriptState.searchQuery}
              oninput={(e) => setSearchQuery((e.target as HTMLInputElement).value)}
              placeholder="Search this transcript"
              class="min-w-0 flex-1 bg-transparent text-[15px] outline-none placeholder:text-ink-muted"
            />
            {#if filtering}<span class="shrink-0 text-[13px] text-ink-muted">{transcriptState.filteredSegments.length} lines</span>{/if}
          </label>
          <span class="text-sm text-ink-muted">Click a time to play from there. Double-click a line to edit it.</span>
        </div>
      {/if}

      <article aria-label="Transcript">
        {#if transcriptState.filteredSegments.length}
          <SegmentList {onRenameSpeaker} />
        {:else}
          <p class="py-10 text-center text-[15px] text-ink-muted">No lines match. Try fewer words, or clear the search.</p>
        {/if}
      </article>
    {:else if jobState.processing}
      <header class="flex flex-col gap-3">
        <span class="text-sm text-ink-muted">Transcribing</span>
        <h1 class="text-[32px] leading-tight font-bold tracking-tight break-words">{jobState.filename || "New recording"}</h1>
        <div class="flex items-center gap-4">
          <div role="progressbar" aria-label="Transcription progress" aria-valuenow={livePct} aria-valuemin="0" aria-valuemax="100" class="h-1.5 flex-1 overflow-hidden rounded-full bg-selected">
            <div class="h-full rounded-full bg-brand transition-all" style="width:{Math.max(livePct, 2)}%"></div>
          </div>
          <span class="text-sm tabular-nums text-ink-muted">{jobState.jobMessage || "Starting"}, {livePct}%</span>
          <button type="button" onclick={cancelJob} class="h-9 rounded-lg px-3 text-sm text-ink-muted hover:bg-surface-alt hover:text-danger">Cancel</button>
        </div>
      </header>
      <article aria-label="Transcript so far" aria-live="polite">
        {#if jobState.liveSegments.length}
          <SegmentList segments={liveAsSegments} liveMode onRenameSpeaker={() => {}} />
        {:else}
          <p class="py-10 text-[15px] text-ink-muted">Lines appear here as they are transcribed.</p>
        {/if}
      </article>
    {:else}
      <div class="flex flex-col items-start gap-4 pt-16">
        <h1 class="text-[32px] leading-tight font-bold tracking-tight">No transcript open</h1>
        <p class="text-[15px] text-ink-muted">Open a recording from the Library, or transcribe something new.</p>
        <div class="flex gap-2">
          <button type="button" onclick={() => switchTab("library")} class="h-11 rounded-xl bg-ink px-4 text-[15px] text-white">Open the Library</button>
          <button type="button" onclick={() => switchTab("transcribe")} class="h-11 rounded-xl border border-border-strong bg-surface px-4 text-[15px]">New transcription</button>
        </div>
      </div>
    {/if}
  </div>
</div>
