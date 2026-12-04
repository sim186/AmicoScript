<script lang="ts">
  import { transcriptState, type TranscriptSegment } from "$lib/transcript.svelte";
  import SegmentRow from "./SegmentRow.svelte";

  let {
    onRenameSpeaker,
    segments,
    liveMode = false,
  }: {
    onRenameSpeaker: (name: string) => void;
    segments?: TranscriptSegment[];
    liveMode?: boolean;
  } = $props();

  const rows = $derived(segments ?? transcriptState.filteredSegments);
  const showActions = $derived(!liveMode && !!transcriptState.recordingId);
</script>

<div id="segments-list" role="list" aria-label="Transcript" class="flex flex-col gap-0.5">
  {#each rows as segment, i (segment.id)}
    <SegmentRow {segment} query={transcriptState.searchQuery} {showActions} showSpeaker={i === 0 || rows[i - 1].speaker !== segment.speaker} {onRenameSpeaker} />
  {/each}
</div>
