<script lang="ts">
  import { jobState, removeBatchItem, clearPendingBatch, newBatch, loadResult } from "$lib/jobs.svelte";

  function statusText(item: (typeof jobState.batchQueue)[number]): string {
    const pct = Math.round(item.progress * 100);
    switch (item.status) {
      case "pending":
        return "Ready";
      case "uploading":
        return `Copying, ${Math.round((item.progress / 0.05) * 100)}%`;
      case "queued":
        return "Waiting";
      case "processing":
        return `Transcribing, ${pct}%`;
      case "done":
        return "Done";
      default:
        return item.message || "Failed";
    }
  }

  const allTerminal = $derived(jobState.batchQueue.every((i) => i.status === "done" || i.status === "error"));
  const pendingCount = $derived(jobState.batchQueue.filter((i) => i.status === "pending").length);

  function fmtBytes(b: number): string {
    return b < 1048576 ? `${(b / 1024).toFixed(0)} KB` : `${(b / 1048576).toFixed(1)} MB`;
  }
</script>

{#if jobState.batchMode}
  <section id="batch-panel" aria-labelledby="batch-heading" class="flex flex-col">
    <div class="mb-2 flex items-baseline justify-between gap-3">
      <h2 id="batch-heading" class="text-lg font-bold">{allTerminal ? "Batch finished" : "This batch"}</h2>
      <p id="batch-count-label" class="text-sm text-ink-muted">{jobState.batchQueue.length} file{jobState.batchQueue.length !== 1 ? "s" : ""}{pendingCount ? `, ${pendingCount} ready` : ""}</p>
    </div>
    <ul id="batch-list" class="flex flex-col border-b border-border">
      {#each jobState.batchQueue as item, idx (item.file.name + item.file.size)}
        {@const pct = Math.round(item.progress * 100)}
        <li class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 border-t border-border py-3.5">
          <span class="flex min-w-0 flex-col gap-0.5">
            <span class="truncate text-[15px] font-medium" title={item.file.name}>{item.file.name}</span>
            <span class="text-[13px] {item.status === 'error' ? 'text-danger' : 'text-ink-muted'}">{fmtBytes(item.file.size)}, {statusText(item)}</span>
          </span>
          <span class="flex items-center gap-1">
            {#if item.status === "done"}
              <button type="button" onclick={() => item.jobId && loadResult(item.jobId, item.recordingId)} class="h-9 rounded-lg px-3 text-sm text-brand transition hover:bg-brand-muted">Open transcript</button>
            {/if}
            {#if item.status === "pending"}
              <button type="button" onclick={() => removeBatchItem(idx)} class="h-9 rounded-lg px-3 text-sm text-ink-muted transition hover:bg-surface-alt hover:text-ink">Remove</button>
            {/if}
          </span>
          {#if item.status === "processing" || item.status === "uploading"}
            <div role="progressbar" aria-label="Progress for {item.file.name}" aria-valuenow={pct} aria-valuemin="0" aria-valuemax="100" class="col-span-2 h-1.5 overflow-hidden rounded-full bg-selected">
              <div class="h-full rounded-full bg-brand transition-all" style="width:{Math.max(pct, 2)}%"></div>
            </div>
          {/if}
        </li>
      {/each}
    </ul>
    <div class="mt-3 flex gap-2">
      {#if pendingCount > 0}
        <button id="batch-clear-all-btn" type="button" onclick={clearPendingBatch} class="h-9 rounded-lg px-3 text-sm text-ink-muted transition hover:bg-surface-alt hover:text-ink">Remove files not started</button>
      {/if}
      {#if allTerminal}
        <button id="batch-new-btn" type="button" onclick={newBatch} class="h-9 rounded-lg border border-border-strong bg-surface px-3 text-sm transition hover:bg-surface-alt">Start a new batch</button>
      {/if}
    </div>
  </section>
{/if}
