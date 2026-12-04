<script lang="ts">
  import { session, toggleDrawer } from "$lib/session.svelte";
  import { queueWidget, toggleQueuePanel } from "$lib/queueWidget.svelte";
  import Sidebar from "./Sidebar.svelte";
  import UpdateBanner from "./UpdateBanner.svelte";
  import ShortcutsOverlay from "./ShortcutsOverlay.svelte";
  import HelpModal from "./HelpModal.svelte";
  import ChangelogModal from "./ChangelogModal.svelte";
  import CommandPalette from "./CommandPalette.svelte";
  import ConsolePanel from "./ConsolePanel.svelte";
  import WatcherOnboardBanner from "../widgets/WatcherOnboardBanner.svelte";
  import WatcherUpdateBanner from "../widgets/WatcherUpdateBanner.svelte";
  import RunningDrawer from "../widgets/RunningDrawer.svelte";
  import AiHub from "../widgets/AiHub.svelte";
  import TranscribeTab from "../transcribe/TranscribeTab.svelte";
  import TranscriptTab from "../transcript/TranscriptTab.svelte";
  import LibraryTab from "../library/LibraryTab.svelte";
  import TagsTab from "../library/TagsTab.svelte";
  import EntityEditModal from "../library/EntityEditModal.svelte";
  import SettingsPage from "../settings/SettingsPage.svelte";

  let { hfTokenPreview, hfTokenMasked }: { hfTokenPreview: string; hfTokenMasked: boolean } = $props();
</script>

<div class="flex h-full w-full overflow-hidden bg-canvas text-ink">
  <Sidebar />

  <div class="flex h-full min-w-0 flex-1 flex-col">
    {#if !session.drawerOpen}
      <div class="flex h-14 shrink-0 items-center gap-3 border-b border-border px-4">
        <button
          type="button"
          onclick={toggleDrawer}
          aria-label="Show menu"
          class="flex h-10 w-10 items-center justify-center rounded-lg text-ink-muted transition hover:bg-surface-alt hover:text-ink"
        >
          <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>
        </button>
        <span class="text-[17px] font-bold tracking-tight">AmicoScript</span>
        {#if queueWidget.jobs.length}
          <button type="button" onclick={() => toggleQueuePanel()} class="ml-auto h-9 rounded-lg border border-border bg-surface px-3 text-sm">
            {queueWidget.jobs.length} running
          </button>
        {/if}
      </div>
    {/if}
    <UpdateBanner />
    <WatcherOnboardBanner />
    <WatcherUpdateBanner />

    <div class="flex min-h-0 flex-1">
      <main class="flex min-w-0 flex-1 flex-col overflow-hidden">
        {#if session.activeTab === "transcribe"}
          <TranscribeTab />
        {:else if session.activeTab === "transcript"}
          <TranscriptTab />
        {:else if session.activeTab === "tags"}
          <TagsTab />
        {:else if session.activeTab === "settings"}
          <SettingsPage {hfTokenPreview} {hfTokenMasked} />
        {:else}
          <LibraryTab />
        {/if}
      </main>
      {#if session.activeTab === "transcript"}<AiHub />{/if}
    </div>
  </div>
</div>

<RunningDrawer />
<ConsolePanel />
<ShortcutsOverlay />
<HelpModal />
<ChangelogModal />
<CommandPalette />
<EntityEditModal />
