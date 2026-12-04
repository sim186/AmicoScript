<script lang="ts">
  import { queueWidget, toggleQueuePanel, attachToJob, cancelQueuedJob, queueStatusLabel } from "$lib/queueWidget.svelte";
  import { watcherState, recordingElapsedLabel, meetingCaptureState } from "$lib/watcher.svelte";
  import { transcribeOptions } from "$lib/transcribeOptions.svelte";
  import { consoleState } from "$lib/consoleLog.svelte";
  import { openSettingsModal } from "$lib/settings.svelte";

  const working = $derived(queueWidget.jobs.filter((j) => j.status !== "queued"));
  const waiting = $derived(queueWidget.jobs.filter((j) => j.status === "queued"));
  const nothing = $derived(!queueWidget.jobs.length && !watcherState.recording);

  let now = $state(Date.now());
  $effect(() => {
    if (!queueWidget.panelOpen || !watcherState.recording) return;
    const t = setInterval(() => (now = Date.now()), 1000);
    return () => clearInterval(t);
  });

  function close(): void {
    toggleQueuePanel(false);
  }

  function jobName(j: { filename?: string; source_url?: string; id: string }): string {
    return (j.filename || j.source_url || "Untitled recording").toString();
  }

  function onKeydown(e: KeyboardEvent): void {
    if (e.key === "Escape" && queueWidget.panelOpen) close();
  }
</script>

<svelte:window onkeydown={onKeydown} />

{#if queueWidget.panelOpen}
  <div role="presentation" class="fixed inset-0 z-40 bg-ink/20" onclick={close}></div>
  <div
    id="running-drawer"
    role="dialog"
    aria-modal="true"
    aria-label="Running now"
    class="fixed inset-y-0 right-0 z-50 flex w-full max-w-[400px] flex-col gap-6 overflow-y-auto border-l border-border bg-surface px-6 py-6 shadow-2xl"
  >
    <div class="flex items-center justify-between">
      <h2 class="text-lg font-bold">Running now</h2>
      <button type="button" onclick={close} aria-label="Close" class="flex h-10 w-10 items-center justify-center rounded-lg text-ink-muted transition hover:bg-surface-alt hover:text-ink">
        <svg class="h-[18px] w-[18px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
      </button>
    </div>

    {#if watcherState.recording}
      <div class="flex items-center gap-3 rounded-xl bg-danger-muted p-3.5" role="status" aria-live="polite">
        <span aria-hidden="true" class="h-2.5 w-2.5 shrink-0 rounded-full bg-danger"></span>
        <span class="flex min-w-0 flex-1 flex-col gap-0.5">
          <span class="text-[15px] font-medium">Recording {watcherState.app || "a call"}</span>
          <span class="text-[13px] tabular-nums text-ink-muted">{recordingElapsedLabel(now)} so far. It is transcribed when the call ends.</span>
        </span>
      </div>
    {/if}

    {#if nothing}
      <p class="text-[15px] leading-relaxed text-ink-muted">Nothing is running. Transcriptions, AI summaries and recorded calls show up here while they work.</p>
    {/if}

    {#if working.length}
      <section aria-labelledby="running-working" class="flex flex-col">
        <h3 id="running-working" class="mb-1 text-sm font-medium text-ink-muted">Working now</h3>
        <ul class="flex flex-col">
          {#each working as job (job.id)}
            {@const pct = Math.round((job.progress || 0) * 100)}
            <li class="flex flex-col gap-2 border-t border-border py-4 first:border-t-0">
              <div class="flex items-start justify-between gap-3">
                <button type="button" onclick={() => attachToJob(job.id)} class="flex min-w-0 flex-col gap-0.5 text-left" title="Follow this transcription">
                  <span class="text-[13px] text-ink-muted">{queueStatusLabel(job.status)}</span>
                  <span class="truncate text-[15px] font-medium hover:text-brand">{jobName(job)}</span>
                </button>
                <button type="button" onclick={() => cancelQueuedJob(job.id)} class="h-9 shrink-0 rounded-lg px-2.5 text-sm text-ink-muted transition hover:bg-surface-alt hover:text-danger">Cancel</button>
              </div>
              <div role="progressbar" aria-label={queueStatusLabel(job.status)} aria-valuenow={pct} aria-valuemin="0" aria-valuemax="100" class="h-1.5 overflow-hidden rounded-full bg-selected">
                <div class="h-full rounded-full bg-brand transition-all" style="width:{Math.max(pct, 2)}%"></div>
              </div>
              <span class="text-[13px] tabular-nums text-ink-muted">{pct}%</span>
            </li>
          {/each}
        </ul>
      </section>
    {/if}

    {#if waiting.length}
      <section aria-labelledby="running-waiting" class="flex flex-col">
        <h3 id="running-waiting" class="mb-1 text-sm font-medium text-ink-muted">Waiting</h3>
        <ul class="flex flex-col">
          {#each waiting as job (job.id)}
            <li class="flex items-center justify-between gap-3 border-t border-border py-3 first:border-t-0">
              <span class="min-w-0 truncate text-[15px]">{jobName(job)}</span>
              <button type="button" onclick={() => cancelQueuedJob(job.id)} class="h-9 shrink-0 rounded-lg px-2.5 text-sm text-ink-muted transition hover:bg-surface-alt hover:text-danger">Remove</button>
            </li>
          {/each}
        </ul>
      </section>
    {/if}

    <section aria-labelledby="running-status" class="flex flex-col">
      <h3 id="running-status" class="mb-1 text-sm font-medium text-ink-muted">Status</h3>
      <dl class="flex flex-col text-[15px]">
        <div class="flex justify-between gap-3 border-t border-border py-2.5 first:border-t-0">
          <dt>Model for new transcriptions</dt>
          <dd>{transcribeOptions.selectedModel}</dd>
        </div>
        <div class="flex justify-between gap-3 border-t border-border py-2.5">
          <dt>Speaker labels</dt>
          <dd>{transcribeOptions.diarize ? "On" : "Off"}</dd>
        </div>
        <div class="flex justify-between gap-3 border-t border-border py-2.5">
          <dt>Record calls automatically</dt>
          <dd>{meetingCaptureState.enabled ? "On" : "Off"}</dd>
        </div>
      </dl>
      <div class="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          onclick={() => {
            close();
            openSettingsModal("transcription");
          }}
          class="h-9 rounded-lg border border-border-strong bg-surface px-3 text-sm transition hover:bg-surface-alt">Change settings</button
        >
        <button
          type="button"
          onclick={() => (consoleState.open = !consoleState.open)}
          aria-pressed={consoleState.open}
          class="h-9 rounded-lg border border-border-strong bg-surface px-3 text-sm transition hover:bg-surface-alt">{consoleState.open ? "Hide logs" : "Show logs"}</button
        >
      </div>
    </section>
  </div>
{/if}
