<script lang="ts">
  import { jobState, cancelJob } from "$lib/jobs.svelte";
  import { switchTab } from "$lib/session.svelte";

  const pct = $derived(Math.max(0, Math.min(100, Math.round(jobState.jobProgress * 100))));
</script>

{#if jobState.processing && !jobState.batchMode}
  <div id="active-job-bar" class="flex flex-col gap-2.5 rounded-2xl border border-border bg-surface px-5 py-4" aria-live="polite">
    <div class="flex items-start justify-between gap-3">
      <div class="flex min-w-0 flex-col gap-0.5">
        <span class="text-[13px] text-ink-muted">Transcribing</span>
        <p id="proc-filename" class="truncate text-[15px] font-medium">{jobState.filename}</p>
      </div>
      <div class="flex shrink-0 gap-1">
        <button type="button" onclick={() => switchTab("transcript")} class="h-9 rounded-lg px-3 text-sm text-brand transition hover:bg-brand-muted">Watch it live</button>
        <button id="cancel-btn" type="button" onclick={cancelJob} class="h-9 rounded-lg px-3 text-sm text-ink-muted transition hover:bg-surface-alt hover:text-danger">Cancel</button>
      </div>
    </div>
    <div id="progress-bar-wrap" role="progressbar" aria-label="Transcription progress" aria-valuenow={pct} aria-valuemin="0" aria-valuemax="100" class="h-1.5 w-full overflow-hidden rounded-full bg-selected">
      <div id="progress-bar" class="h-full rounded-full bg-brand transition-all duration-300" style="width:{pct}%"></div>
    </div>
    <p id="proc-message" class="text-[13px] text-ink-muted">{jobState.jobMessage || "Starting"}, <span id="proc-percent">{pct}%</span></p>
  </div>
{/if}
