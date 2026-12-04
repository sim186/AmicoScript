<script lang="ts">
  import { transcribeOptions, selectModel, selectLanguage, setDiarize, MODELS, LANGUAGES } from "$lib/transcribeOptions.svelte";
  import { openSettingsModal } from "$lib/settings.svelte";

  const langLabel = $derived(LANGUAGES.find(([c]) => c === transcribeOptions.selectedLanguage)?.[1] || "any language");
  const speakersLabel = $derived(transcribeOptions.diarize ? "tell speakers apart" : "skip speakers");
  /** Native selects size to their widest option; size each to its chosen words instead. */
  function fit(label: string): string {
    return `width: calc(${label.length}ch + 8px)`;
  }

  const model = $derived(MODELS.find((m) => m.id === transcribeOptions.selectedModel));
  const modelHint = $derived(
    model?.id.startsWith("large")
      ? "Large models are the most accurate and the slowest."
      : model?.id === "medium"
        ? "Medium is accurate and a little faster than large."
        : "Smaller models finish sooner but make more mistakes.",
  );
</script>

<section aria-label="Options" class="flex flex-col gap-2.5">
  <p class="max-w-[34em] font-serif text-[21px] leading-[1.75]">
    Listen for
    <select id="language-select" class="sentence-select" aria-label="Language" style={fit(langLabel)} value={transcribeOptions.selectedLanguage} onchange={(e) => selectLanguage((e.target as HTMLSelectElement).value)}>
      {#each LANGUAGES as [code, label] (code)}<option value={code}>{label}</option>{/each}
    </select>, use the
    <select id="model-select" class="sentence-select" aria-label="Model" style={fit(transcribeOptions.selectedModel)} value={transcribeOptions.selectedModel} onchange={(e) => selectModel((e.target as HTMLSelectElement).value)}>
      {#each MODELS as m (m.id)}<option value={m.id}>{m.id}</option>{/each}
    </select>
    model, and
    <select id="diarize-select" class="sentence-select" aria-label="Speakers" style={fit(speakersLabel)} value={transcribeOptions.diarize ? "on" : "off"} onchange={(e) => setDiarize((e.target as HTMLSelectElement).value === "on")}>
      <option value="off">skip speakers</option>
      <option value="on">tell speakers apart</option>
    </select>.
  </p>
  <p class="text-sm leading-relaxed text-ink-muted">
    {modelHint}
    {#if transcribeOptions.diarize}
      Telling speakers apart takes longer and needs a Hugging Face token.
    {/if}
    <button type="button" onclick={() => openSettingsModal("transcription")} class="text-brand hover:text-brand-hover hover:underline">More options</button>
  </p>
</section>
