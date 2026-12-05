<script lang="ts">
  import { onMount } from "svelte";
  import { modelStore, loadStoredModels, deleteStoredModel, formatBytes } from "$lib/modelStore.svelte";
  import { MODELS } from "$lib/transcribeOptions.svelte";

  /** Two-step delete: the first click arms, the second deletes. */
  let armed = $state("");

  onMount(loadStoredModels);

  function label(m: { model_id: string; kind: string }): string {
    if (m.kind === "speaker-labels") return `Speaker labels (${m.model_id.replace("pyannote/", "")})`;
    return MODELS.find((x) => x.id === m.model_id)?.name ?? m.model_id;
  }

  function lastUsed(ts: number | null): string {
    if (!ts) return "";
    const days = Math.floor((Date.now() / 1000 - ts) / 86400);
    if (days < 1) return "used today";
    if (days === 1) return "used yesterday";
    return `used ${days} days ago`;
  }

  function details(m: { size_bytes: number; last_used: number | null; loaded: boolean }): string {
    const parts = [formatBytes(m.size_bytes)];
    if (m.last_used) parts.push(lastUsed(m.last_used));
    if (m.loaded) parts.push("in memory");
    return parts.join(" · ");
  }

  async function onDelete(repoId: string): Promise<void> {
    if (armed !== repoId) {
      armed = repoId;
      return;
    }
    armed = "";
    await deleteStoredModel(repoId);
  }
</script>

<div id="model-storage" class="flex flex-col gap-3 text-sm">
  {#if modelStore.loading && !modelStore.models.length}
    <p class="text-ink-muted">Checking downloaded models…</p>
  {:else if !modelStore.models.length && !modelStore.error}
    <p class="text-ink-muted">No models downloaded yet. A model downloads the first time you use it.</p>
  {:else}
    <ul class="flex flex-col divide-y divide-border rounded-xl border border-border">
      {#each modelStore.models as m (m.repo_id)}
        <li class="flex items-center gap-3 px-3 py-2.5">
          <div class="flex min-w-0 flex-1 flex-col">
            <span class="truncate font-medium text-ink">{label(m)}</span>
            <span class="text-ink-muted">{details(m)}</span>
          </div>
          <button
            type="button"
            onclick={() => onDelete(m.repo_id)}
            onblur={() => armed === m.repo_id && (armed = "")}
            disabled={modelStore.deleting !== ""}
            aria-label={armed === m.repo_id ? `Confirm deleting ${label(m)}` : `Delete ${label(m)}`}
            class="h-8 shrink-0 rounded-lg border px-3 transition disabled:cursor-not-allowed disabled:opacity-50
              {armed === m.repo_id ? 'border-danger bg-danger-muted text-danger' : 'border-border text-ink-muted hover:border-danger hover:text-danger'}"
          >
            {#if modelStore.deleting === m.repo_id}Deleting…{:else if armed === m.repo_id}Delete {formatBytes(m.size_bytes)}?{:else}Delete{/if}
          </button>
        </li>
      {/each}
    </ul>
    <p class="text-ink-muted">Total: {formatBytes(modelStore.totalBytes)}. A deleted model downloads again the next time you use it.</p>
  {/if}
  {#if modelStore.error}
    <p class="text-danger" role="alert">{modelStore.error}</p>
  {/if}
</div>
