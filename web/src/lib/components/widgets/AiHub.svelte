<script lang="ts">
  import {
    aiHubState,
    closeHub,
    setAnalyzeType,
    runAnalysis,
    stopAnalysis,
    loadPastCount,
    renderMarkdown,
    ANALYSIS_LABELS,
    type AnalysisType,
  } from "$lib/aiHub.svelte";
  import { transcriptState } from "$lib/transcript.svelte";
  import { llmSettings } from "$lib/llm.svelte";
  import { viewport } from "$lib/session.svelte";
  import { openSettingsModal } from "$lib/settings.svelte";

  const QUICK: [AnalysisType, string][] = [
    ["summary", "Summary"],
    ["action_items", "Action items"],
    ["translate", "Translate"],
  ];

  const busy = $derived(!!aiHubState.jobId);
  let question = $state("");
  let translating = $state(false);
  let copiedId = $state<string | null>(null);
  let bodyEl: HTMLDivElement | undefined = $state();

  $effect(() => {
    const id = transcriptState.recordingId;
    if (aiHubState.open && id && aiHubState.savedFor !== id) loadPastCount(id);
  });

  $effect(() => {
    aiHubState.messages.length;
    if (bodyEl) bodyEl.scrollTop = bodyEl.scrollHeight;
  });

  function quick(type: AnalysisType): void {
    if (busy) return;
    if (type === "translate") {
      translating = !translating;
      return;
    }
    translating = false;
    setAnalyzeType(type);
    runAnalysis();
  }

  function runTranslate(e: SubmitEvent): void {
    e.preventDefault();
    translating = false;
    setAnalyzeType("translate");
    runAnalysis();
  }

  function ask(e: SubmitEvent): void {
    e.preventDefault();
    const q = question.trim();
    if (!q || busy) return;
    aiHubState.customPrompt = q;
    setAnalyzeType("custom");
    runAnalysis();
    question = "";
  }

  async function copy(id: string, text: string): Promise<void> {
    try {
      await navigator.clipboard.writeText(text);
      copiedId = id;
      setTimeout(() => (copiedId = null), 1500);
    } catch {
      /* clipboard blocked */
    }
  }

  function when(ts: number): string {
    return new Date(ts * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short" });
  }
</script>

{#if aiHubState.open}
  {#if viewport.mobile}
    <div role="presentation" class="fixed inset-0 z-40 bg-ink/20" onclick={closeHub}></div>
  {/if}
  <aside
    id="ask-drawer"
    aria-label="Ask about this recording"
    class="flex h-full w-full max-w-[420px] shrink-0 flex-col border-l border-border bg-surface {viewport.mobile ? 'fixed inset-y-0 right-0 z-50 shadow-2xl' : ''}"
  >
    <div class="flex items-start justify-between gap-3 px-6 pt-6 pb-4">
      <div class="flex min-w-0 flex-col gap-1">
        <h2 class="text-lg font-bold">Ask about this recording</h2>
        <p class="text-[13px] leading-snug text-ink-muted">
          {#if llmSettings.modelName}
            Uses {llmSettings.modelName}. Answers only use this transcript.
          {:else}
            No AI model is set up yet.
            <button type="button" onclick={() => openSettingsModal("ai")} class="text-brand underline">Set one up</button>
          {/if}
        </p>
      </div>
      <button type="button" onclick={closeHub} aria-label="Close" class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-ink-muted transition hover:bg-surface-alt hover:text-ink">
        <svg class="h-[18px] w-[18px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
      </button>
    </div>

    {#if !transcriptState.recordingId}
      <p class="px-6 text-[15px] text-ink-muted">Open a finished transcript to ask about it.</p>
    {:else}
      <div class="flex flex-col gap-3 border-b border-border px-6 pb-4">
        <div class="flex flex-wrap gap-2">
          {#each QUICK as [type, label] (type)}
            <button
              type="button"
              disabled={busy}
              onclick={() => quick(type)}
              aria-expanded={type === "translate" ? translating : undefined}
              class="h-9 rounded-lg border px-3 text-sm transition disabled:opacity-50 {type === 'translate' && translating
                ? 'border-brand bg-brand-muted text-brand-hover'
                : 'border-border-strong bg-surface hover:bg-surface-alt'}"
            >
              {label}
            </button>
          {/each}
        </div>
        {#if translating}
          <form onsubmit={runTranslate} class="flex gap-2">
            <label class="flex h-9 flex-1 items-center rounded-lg border border-border-strong px-3 focus-within:border-brand">
              <span class="sr-only">Translate into</span>
              <!-- svelte-ignore a11y_autofocus -->
              <input bind:value={aiHubState.targetLanguage} autofocus placeholder="Into which language? English if empty" class="min-w-0 flex-1 bg-transparent text-sm outline-none" />
            </label>
            <button type="submit" class="h-9 rounded-lg bg-brand px-3 text-sm text-white">Translate</button>
          </form>
        {/if}
      </div>

      <div bind:this={bodyEl} class="flex flex-1 flex-col gap-6 overflow-y-auto px-6 py-5">
        {#if aiHubState.saved.length}
          <section aria-label="Saved results" class="flex flex-col gap-2">
            {#each aiHubState.saved as a, i (a.id)}
              <details open={i === 0 && !aiHubState.messages.length} class="group rounded-xl border border-border">
                <summary class="flex cursor-pointer list-none items-baseline justify-between gap-3 px-4 py-3">
                  <span class="text-[15px] font-bold">{ANALYSIS_LABELS[a.analysis_type] || a.analysis_type}{a.target_language ? `, ${a.target_language}` : ""}</span>
                  <span class="text-[13px] text-ink-muted">{a.auto_generated ? "Made after the call" : "Saved"} {when(a.created_at)}</span>
                </summary>
                <div class="flex flex-col gap-3 px-4 pb-4">
                  <div class="prose-ai font-serif text-base leading-[1.65]">{@html renderMarkdown(a.result_text || "")}</div>
                  <button type="button" onclick={() => copy(a.id, a.result_text)} class="h-8 self-start rounded-lg border border-border-strong px-3 text-sm hover:bg-surface-alt">
                    {copiedId === a.id ? "Copied" : "Copy"}
                  </button>
                </div>
              </details>
            {/each}
          </section>
        {:else if !aiHubState.messages.length}
          <p class="text-[15px] leading-relaxed text-ink-muted">Nothing saved for this recording yet. Pick Summary or Action items, or ask a question below. Results are kept with the recording.</p>
        {/if}

        {#if aiHubState.messages.length}
          <section aria-label="This session" aria-live="polite" class="flex flex-col gap-4">
            {#each aiHubState.messages as m (m.id)}
              {#if m.role === "user"}
                <p class="max-w-[85%] self-end rounded-xl bg-ink px-3.5 py-2.5 text-[15px] leading-snug text-white">{@html m.html}</p>
              {:else if m.spinner}
                <div class="flex flex-col gap-2">
                  <span class="text-[13px] text-ink-muted">{m.spinner}</span>
                  {#if m.html}<div class="prose-ai font-serif text-base leading-[1.65]">{@html m.html}</div>{/if}
                </div>
              {:else}
                <div class="prose-ai max-w-[95%] font-serif text-base leading-[1.65]">{@html m.html}</div>
              {/if}
            {/each}
          </section>
        {/if}
      </div>

      <form onsubmit={ask} class="flex flex-col gap-2 border-t border-border px-6 pt-4 pb-6">
        <div class="flex gap-2">
          <label class="flex h-11 flex-1 items-center rounded-xl border border-border-strong px-3.5 focus-within:border-brand">
            <span class="sr-only">Your question</span>
            <input bind:value={question} placeholder="Ask a question about this recording" class="min-w-0 flex-1 bg-transparent text-[15px] outline-none placeholder:text-ink-muted" />
          </label>
          {#if busy}
            <button type="button" onclick={stopAnalysis} class="h-11 rounded-xl border border-border-strong px-4 text-[15px]">Stop</button>
          {:else}
            <button type="submit" class="h-11 rounded-xl bg-brand px-4 text-[15px] text-white hover:bg-brand-hover">Ask</button>
          {/if}
        </div>
        <label class="flex items-center gap-2 text-[13px] text-ink-muted">
          Answer in
          <input bind:value={aiHubState.outputLanguage} placeholder="the recording's language" class="h-8 min-w-0 flex-1 rounded-md border border-border px-2 text-[13px] text-ink outline-none focus:border-brand" />
        </label>
      </form>
    {/if}
  </aside>
{/if}
