<script lang="ts">
  import { jobState, startTranscription, hideError } from "$lib/jobs.svelte";
  import DropZone from "./DropZone.svelte";
  import BatchPanel from "./BatchPanel.svelte";
  import ActiveJobBar from "./ActiveJobBar.svelte";
  import TranscribeOptions from "./TranscribeOptions.svelte";

  const pendingCount = $derived(jobState.batchQueue.filter((i) => i.status === "pending").length);
  const startLabel = $derived(jobState.batchMode ? `Transcribe ${pendingCount} file${pendingCount !== 1 ? "s" : ""}` : "Transcribe");
  const startDisabled = $derived(jobState.batchMode ? pendingCount === 0 : !jobState.selectedFile);
</script>

<div id="tab-transcribe" class="flex-1 overflow-y-auto" role="tabpanel">
  <div class="mx-auto flex max-w-[760px] flex-col gap-8 px-5 pt-12 pb-16 md:px-10">
    <h1 class="text-[32px] leading-tight font-bold tracking-tight">What should we transcribe?</h1>

    <ActiveJobBar />

    {#if jobState.errorMessage}
      <div id="error-msg" role="alert" class="flex items-start justify-between gap-3 rounded-xl bg-danger-muted px-4 py-3 text-[15px] text-danger">
        <span>{jobState.errorMessage}</span>
        <button type="button" onclick={hideError} class="shrink-0 text-sm underline">Dismiss</button>
      </div>
    {/if}

    <DropZone />
    <TranscribeOptions />

    {#if !jobState.processing || jobState.batchMode}
      <div>
        <button
          id="start-btn"
          type="button"
          disabled={startDisabled}
          onclick={() => startTranscription()}
          class="h-12 rounded-xl bg-brand px-6 text-base font-medium text-white transition hover:bg-brand-hover disabled:cursor-not-allowed disabled:bg-border-strong disabled:text-ink-muted"
        >
          {startLabel}
        </button>
        {#if startDisabled && !jobState.batchMode}
          <p class="mt-2 text-sm text-ink-muted">Add a file or a link first.</p>
        {/if}
      </div>
    {/if}

    <BatchPanel />
  </div>
</div>
