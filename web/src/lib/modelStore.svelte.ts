import { describeApiError } from "./apiError";
import { clientLog } from "./consoleLog.svelte";

export interface StoredModel {
  repo_id: string;
  model_id: string;
  kind: "transcription" | "speaker-labels";
  size_bytes: number;
  last_used: number | null;
  loaded: boolean;
}

export const modelStore = $state({
  models: [] as StoredModel[],
  totalBytes: 0,
  loading: false,
  error: "",
  /** repo_id currently being deleted */
  deleting: "",
});

export function formatBytes(bytes: number): string {
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`;
  if (bytes >= 1e6) return `${Math.round(bytes / 1e6)} MB`;
  return `${Math.max(1, Math.round(bytes / 1e3))} KB`;
}

export async function loadStoredModels(): Promise<void> {
  modelStore.loading = true;
  modelStore.error = "";
  try {
    const res = await fetch("/api/models/disk");
    if (!res.ok) {
      modelStore.error = await describeApiError(res, "Could not list the downloaded models.");
      return;
    }
    const data = await res.json();
    modelStore.models = data.models ?? [];
    modelStore.totalBytes = data.total_bytes ?? 0;
  } catch {
    modelStore.error = "Could not list the downloaded models.";
  } finally {
    modelStore.loading = false;
  }
}

export async function deleteStoredModel(repoId: string): Promise<void> {
  modelStore.deleting = repoId;
  modelStore.error = "";
  try {
    const res = await fetch(`/api/models/disk/${repoId}`, { method: "DELETE" });
    if (!res.ok) {
      modelStore.error = await describeApiError(res, "Could not delete the model.");
      return;
    }
    const data = await res.json();
    clientLog(`Deleted model ${repoId}, freed ${formatBytes(data.freed_bytes ?? 0)}`);
    await loadStoredModels();
  } catch {
    modelStore.error = "Could not delete the model.";
  } finally {
    modelStore.deleting = "";
  }
}
