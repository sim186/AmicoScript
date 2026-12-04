<script lang="ts">
  import { watcherState, meetingCaptureState, toggleMeetingCapture, autoSummaryState, toggleAutoSummary } from "$lib/watcher.svelte";
  import Toggle from "$lib/components/Toggle.svelte";

  const statusLine = $derived(
    watcherState.alive && watcherState.unsupported
      ? `The call recorder is running. ${watcherState.unsupported}`
      : watcherState.alive
        ? watcherState.recording
          ? "The call recorder is running and recording now."
          : "The call recorder is running."
        : watcherState.canInstall
          ? "The call recorder isn't running. Set it up below."
          : "The call recorder isn't available on this system.",
  );
  const statusClass = $derived(
    watcherState.alive && watcherState.unsupported
      ? "text-warning"
      : watcherState.alive
        ? "text-good"
        : watcherState.canInstall
          ? "text-warning"
          : "text-ink-muted",
  );
</script>

<div class="flex flex-col gap-3">
  <div class="flex items-center gap-2">
    <Toggle
      id="meeting-capture-toggle"
      checked={meetingCaptureState.enabled}
      onchange={toggleMeetingCapture}
      label="Enable meeting auto-capture"
    />
    <span class="text-[15px] text-ink">Record calls automatically</span>
  </div>

  <p id="watcher-state-line" class="text-[13px] leading-tight {statusClass}">{statusLine}</p>

  {#if watcherState.installer && !watcherState.alive}
    <a
      id="watcher-setup-link"
      href={watcherState.installer.url}
      download={watcherState.installer.name}
      title={watcherState.installer.hint}
      class="text-[13px] font-semibold text-brand hover:underline"
    >
      Set it up ({watcherState.installer.name})
    </a>
  {/if}

  <div class="flex items-center gap-2 border-t border-border pt-3">
    <Toggle id="auto-summary-toggle" checked={autoSummaryState.enabled} onchange={toggleAutoSummary} label="Auto-summarize meetings" />
    <span class="text-[15px] text-ink">Write a summary when a call ends</span>
  </div>
  {#if !autoSummaryState.llmConfigured}
    <p id="auto-summary-hint" class="text-[13px] leading-tight text-ink-muted">Needs an AI model. Set one up under AI.</p>
  {/if}
</div>
