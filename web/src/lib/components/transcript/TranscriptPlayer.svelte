<script lang="ts">
  import { onDestroy } from "svelte";
  import { transcriptState, speakerColor, toggleSpeakerFilter, renameSpeaker, fmtDur } from "$lib/transcript.svelte";
  import { playerState, createWaveform, destroyWaveform, togglePlayPause, setSpeed, seekToSegment } from "$lib/waveform.svelte";

  let container: HTMLDivElement | undefined;

  $effect(() => {
    const url = transcriptState.audioUrl;
    if (url && container) createWaveform(container, url);
  });

  onDestroy(() => destroyWaveform());

  const result = $derived(transcriptState.result);
  const total = $derived(playerState.duration || result?.duration || 0);

  /** Consecutive segments by the same speaker, merged into one turn. */
  const turns = $derived.by(() => {
    if (!result?.speakers.length || !total) return [];
    const out: { speaker: string; start: number; end: number }[] = [];
    for (const s of result.segments) {
      if (!s.speaker) continue;
      const last = out[out.length - 1];
      if (last && last.speaker === s.speaker && s.start - last.end < 2) last.end = s.end;
      else out.push({ speaker: s.speaker, start: s.start, end: s.end });
    }
    return out;
  });

  function onRename(name: string): void {
    const next = window.prompt(`New name for "${name}":`, name);
    if (next && next.trim() && next !== name) renameSpeaker(name, next.trim());
  }
</script>

<section aria-label="Player" class="flex flex-col gap-3 rounded-2xl border border-border bg-surface px-5 pt-5 pb-4">
  <div class="flex items-center gap-4">
    <button
      type="button"
      onclick={togglePlayPause}
      disabled={!playerState.ready}
      aria-label={playerState.playing ? "Pause" : "Play"}
      class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brand text-white transition hover:bg-brand-hover disabled:bg-border-strong"
    >
      {#if playerState.playing}
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1" /><rect x="14" y="5" width="4" height="14" rx="1" /></svg>
      {:else}
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z" /></svg>
      {/if}
    </button>
    <div class="flex min-w-0 flex-1 flex-col gap-1.5">
      <div bind:this={container} class="min-h-[56px] w-full" aria-label="Audio waveform"></div>
      {#if turns.length}
        <div class="relative h-2 w-full overflow-hidden rounded-full bg-selected" aria-label="Who spoke when">
          {#each turns as t, i (i)}
            <button
              type="button"
              onclick={() => seekToSegment(t.start)}
              title="{t.speaker} at {fmtDur(t.start)}"
              aria-label="{t.speaker} at {fmtDur(t.start)}"
              class="absolute inset-y-0 transition hover:opacity-70"
              style="left:{(t.start / total) * 100}%; width:max(2px, {((t.end - t.start) / total) * 100}%); background:{speakerColor(t.speaker)}"
            ></button>
          {/each}
        </div>
      {/if}
    </div>
  </div>
  {#if !playerState.ready}
    <p class="pl-[60px] text-sm text-ink-muted">{playerState.loadError ? "This file can't be played here, but the transcript still works." : "Loading the audio"}</p>
  {/if}
  <div class="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 pl-[60px] text-sm">
    <span class="flex items-center gap-4">
      <span class="tabular-nums"><strong class="font-medium">{fmtDur(playerState.currentTime)}</strong> <span class="text-ink-muted">of {fmtDur(total)}</span></span>
      <label class="flex items-center gap-1.5 text-ink-muted">
        <span class="sr-only">Playback speed</span>
        <select id="speed-select" value={String(playerState.speed)} onchange={(e) => setSpeed(parseFloat((e.target as HTMLSelectElement).value))} class="h-8 rounded-md border border-border bg-surface px-1.5 text-sm text-ink">
          {#each ["0.5", "0.75", "1", "1.25", "1.5", "2"] as r (r)}<option value={r}>{r}×</option>{/each}
        </select>
      </label>
    </span>
    {#if result?.speakers.length}
      <span class="flex flex-wrap gap-x-4 gap-y-1">
        {#each result.speakers as speaker (speaker)}
          {@const active = transcriptState.activeSpeakerFilter === speaker}
          <span class="group flex items-center gap-1">
            <button
              type="button"
              onclick={() => toggleSpeakerFilter(speaker)}
              aria-pressed={active}
              title={active ? "Show everyone" : `Show only ${speaker}`}
              class="flex items-center gap-2 rounded-md px-1 py-0.5 {active ? 'bg-selected font-medium' : ''}"
            >
              <span class="h-2.5 w-2.5 rounded-full" style="background:{speakerColor(speaker)}"></span>{speaker}
            </button>
            <button type="button" onclick={() => onRename(speaker)} class="text-[13px] text-ink-muted opacity-0 transition group-hover:opacity-100 focus:opacity-100 hover:text-brand">Rename</button>
          </span>
        {/each}
      </span>
    {:else if result}
      <span class="text-ink-muted">No speaker labels</span>
    {/if}
  </div>
</section>
