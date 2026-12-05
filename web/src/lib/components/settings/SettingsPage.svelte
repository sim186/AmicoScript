<script lang="ts">
  import { transcribeOptions, selectModel, selectLanguage, MODELS, LANGUAGES } from "$lib/transcribeOptions.svelte";
  import CloudPowerSection from "../sidebar/CloudPowerSection.svelte";
  import DiarizationSection from "../sidebar/DiarizationSection.svelte";
  import MeetingCaptureSection from "../sidebar/MeetingCaptureSection.svelte";
  import LlmSettingsSection from "../sidebar/LlmSettingsSection.svelte";
  import BenchmarkSection from "../sidebar/BenchmarkSection.svelte";
  import ModelStorageSection from "../sidebar/ModelStorageSection.svelte";
  import SecuritySection from "../sidebar/SecuritySection.svelte";
  import BackupSection from "../sidebar/BackupSection.svelte";

  let { hfTokenPreview, hfTokenMasked }: { hfTokenPreview: string; hfTokenMasked: boolean } = $props();

  const JUMP: [string, string][] = [
    ["settings-transcription", "New transcriptions"],
    ["settings-general", "Calls"],
    ["settings-ai", "AI"],
    ["settings-advanced", "Security and backup"],
  ];

  function jump(id: string): void {
    document.getElementById(id)?.scrollIntoView({ block: "start", behavior: "smooth" });
  }
</script>

{#snippet block(title: string, hint: string)}
  <div class="flex flex-col gap-1">
    <h3 class="text-base font-bold">{title}</h3>
    <p class="max-w-[56ch] text-sm leading-relaxed text-ink-muted">{hint}</p>
  </div>
{/snippet}

<div id="tab-settings" class="flex-1 overflow-y-auto" role="tabpanel">
  <div class="mx-auto flex max-w-[760px] flex-col gap-10 px-5 pt-12 pb-24 md:px-10">
    <header class="flex flex-col gap-4">
      <h1 class="text-[32px] leading-tight font-bold tracking-tight">Settings</h1>
      <nav aria-label="Settings sections" class="flex flex-wrap gap-2">
        {#each JUMP as [id, label] (id)}
          <button type="button" onclick={() => jump(id)} class="h-9 rounded-lg bg-selected px-3 text-sm transition hover:bg-border">{label}</button>
        {/each}
      </nav>
    </header>

    <section id="settings-transcription" aria-labelledby="h-transcription" class="flex scroll-mt-8 flex-col gap-6">
      <div class="flex flex-col gap-1 border-b border-border pb-3">
        <h2 id="h-transcription" class="text-xl font-bold">New transcriptions</h2>
        <p class="text-sm text-ink-muted">The starting choices on the Transcribe screen. You can still change them each time.</p>
      </div>
      <div class="grid gap-5 sm:grid-cols-2">
        <label class="flex flex-col gap-1.5">
          <span class="text-[15px] font-medium">Language</span>
          <select value={transcribeOptions.selectedLanguage} onchange={(e) => selectLanguage((e.target as HTMLSelectElement).value)} class="h-11 rounded-xl border border-border-strong bg-surface px-3 text-[15px]">
            {#each LANGUAGES as [code, label] (code)}<option value={code}>{code ? label : "Detect it for me"}</option>{/each}
          </select>
        </label>
        <label class="flex flex-col gap-1.5">
          <span class="text-[15px] font-medium">Model</span>
          <select value={transcribeOptions.selectedModel} onchange={(e) => selectModel((e.target as HTMLSelectElement).value)} class="h-11 rounded-xl border border-border-strong bg-surface px-3 text-[15px]">
            {#each MODELS as m (m.id)}<option value={m.id}>{m.name}, {m.note.toLowerCase()}</option>{/each}
          </select>
        </label>
      </div>
      {@render block("Speaker labels", "Labels who is talking. It is slower, and needs a free Hugging Face token the first time.")}
      <DiarizationSection {hfTokenPreview} {hfTokenMasked} />
      {@render block("Cloud Power", "Runs transcription on a free Google Colab GPU instead of this computer. Audio leaves this computer while it runs.")}
      <CloudPowerSection />
      {@render block("Speed test", "Measures how fast this computer transcribes a short clip, so you can pick a model.")}
      <BenchmarkSection />
      {@render block("Downloaded models", "Models take up disk space once downloaded. Delete the ones you no longer use to free it.")}
      <ModelStorageSection />
    </section>

    <section id="settings-general" aria-labelledby="h-calls" class="flex scroll-mt-8 flex-col gap-6">
      <div class="flex flex-col gap-1 border-b border-border pb-3">
        <h2 id="h-calls" class="text-xl font-bold">Calls</h2>
        <p class="text-sm text-ink-muted">Record Teams, Zoom, Meet and WhatsApp calls automatically, then transcribe them.</p>
      </div>
      <MeetingCaptureSection />
    </section>

    <section id="settings-ai" aria-labelledby="h-ai" class="flex scroll-mt-8 flex-col gap-6">
      <div class="flex flex-col gap-1 border-b border-border pb-3">
        <h2 id="h-ai" class="text-xl font-bold">AI</h2>
        <p class="text-sm text-ink-muted">The local model used for summaries, action items and questions about a recording.</p>
      </div>
      <LlmSettingsSection />
    </section>

    <section id="settings-advanced" aria-labelledby="h-advanced" class="flex scroll-mt-8 flex-col gap-6">
      <div class="flex flex-col gap-1 border-b border-border pb-3">
        <h2 id="h-advanced" class="text-xl font-bold">Security and backup</h2>
      </div>
      {@render block("Password", "Ask for a password before anyone can open AmicoScript from another device.")}
      <SecuritySection />
      {@render block("Backup", "Save every recording, transcript and summary to one file, or bring a backup back in.")}
      <BackupSection />
    </section>
  </div>
</div>
