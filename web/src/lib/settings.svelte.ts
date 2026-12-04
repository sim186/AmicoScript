import { switchTab } from "./session.svelte";

export type SettingsSection = "transcription" | "general" | "ai" | "advanced";

export const settingsState = $state({
  section: "transcription" as SettingsSection,
});

/** Settings is a page now; the name is kept so existing callers keep working. */
export function openSettingsModal(section?: SettingsSection): void {
  if (section) settingsState.section = section;
  switchTab("settings");
  if (section) {
    requestAnimationFrame(() => document.getElementById(`settings-${section}`)?.scrollIntoView({ block: "start", behavior: "smooth" }));
  }
}
