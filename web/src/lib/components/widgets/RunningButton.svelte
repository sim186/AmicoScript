<script lang="ts">
  import { queueWidget, toggleQueuePanel, queueStatusLabel } from "$lib/queueWidget.svelte";
  import { watcherState } from "$lib/watcher.svelte";

  const active = $derived(queueWidget.jobs.filter((j) => j.status !== "queued"));
  const count = $derived(queueWidget.jobs.length + (watcherState.recording ? 1 : 0));
  const first = $derived(active[0] || queueWidget.jobs[0]);
  const detail = $derived.by(() => {
    if (watcherState.recording) return `Recording ${watcherState.app || "a call"}`;
    if (!first) return "";
    const name = (first.filename || first.source_url || "").toString();
    const pct = Math.round((first.progress || 0) * 100);
    return first.status === "queued" ? `Waiting: ${name}` : `${queueStatusLabel(first.status)} ${name}, ${pct}%`;
  });
</script>

<button
  type="button"
  id="running-btn"
  onclick={() => toggleQueuePanel()}
  aria-expanded={queueWidget.panelOpen}
  aria-controls="running-drawer"
  class="flex min-h-[52px] w-full items-center gap-2.5 rounded-xl border px-3 py-2 text-left transition {count
    ? 'border-border bg-surface hover:border-border-strong'
    : 'border-transparent hover:bg-surface-alt'}"
>
  {#if count}
    <span aria-hidden="true" class="h-2 w-2 shrink-0 rounded-full {watcherState.recording ? 'bg-danger' : 'bg-brand'}"></span>
    <span class="flex min-w-0 flex-1 flex-col gap-0.5">
      <span class="text-sm font-medium">{count} running</span>
      <span class="truncate text-[13px] text-ink-muted">{detail}</span>
    </span>
  {:else}
    <span class="flex-1 text-sm text-ink-muted">Nothing running</span>
  {/if}
  <svg class="h-4 w-4 shrink-0 text-ink-muted" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6" /></svg>
</button>
