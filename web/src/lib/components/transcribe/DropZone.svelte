<script lang="ts">
  import { jobState, handleFile, handleFiles, clearFile, startUrlTranscription } from "$lib/jobs.svelte";

  let fileInput: HTMLInputElement | undefined;
  let folderInput: HTMLInputElement | undefined;
  let dragging = $state(false);

  function isLikelyUrl(value: string): boolean {
    if (!value) return false;
    try {
      const u = new URL(value.trim());
      return u.protocol === "http:" || u.protocol === "https:";
    } catch {
      return false;
    }
  }

  async function collectFilesFromEntries(entries: any[]): Promise<File[]> {
    return new Promise((resolve) => {
      const files: File[] = [];
      let pending = 0;
      function readEntry(entry: any) {
        if (entry.isFile) {
          pending++;
          entry.file((file: File) => {
            files.push(file);
            pending--;
            if (pending === 0) resolve(files);
          });
        } else if (entry.isDirectory) {
          pending++;
          const reader = entry.createReader();
          function readBatch() {
            reader.readEntries((batch: any[]) => {
              if (batch.length === 0) {
                pending--;
                if (pending === 0) resolve(files);
                return;
              }
              batch.forEach(readEntry);
              readBatch();
            });
          }
          readBatch();
        }
      }
      if (entries.length === 0) {
        resolve(files);
        return;
      }
      entries.forEach(readEntry);
    });
  }

  function onFileInputChange() {
    if (!fileInput?.files?.length) return;
    const files = Array.from(fileInput.files);
    if (files.length === 1) handleFile(files[0]);
    else handleFiles(files);
    fileInput.value = "";
  }

  function onFolderInputChange() {
    if (!folderInput?.files?.length) return;
    const files = Array.from(folderInput.files);
    if (files.length === 1) handleFile(files[0]);
    else handleFiles(files);
    folderInput.value = "";
  }

  let linkValue = $state("");
  let linkError = $state("");

  function onLinkSubmit(e: SubmitEvent) {
    e.preventDefault();
    const value = linkValue.trim();
    if (!value) return;
    if (!isLikelyUrl(value)) {
      linkError = "That doesn't look like a link. Paste the full address, starting with https://";
      return;
    }
    linkError = "";
    startUrlTranscription(value);
    linkValue = "";
  }

  async function onDrop(e: DragEvent) {
    e.preventDefault();
    dragging = false;
    const dt = e.dataTransfer;
    if (!dt) return;

    const droppedText = (dt.getData("text/uri-list") || dt.getData("text/plain") || "").trim();
    if (!dt.files.length && isLikelyUrl(droppedText)) {
      startUrlTranscription(droppedText);
      return;
    }

    const items = Array.from(dt.items || []);
    const entries = items.map((i: any) => i.webkitGetAsEntry?.()).filter(Boolean);
    if (entries.length && entries.some((en: any) => en.isDirectory)) {
      const files = await collectFilesFromEntries(entries);
      if (files.length === 1) handleFile(files[0]);
      else handleFiles(files);
      return;
    }

    const files = Array.from(dt.files);
    if (files.length === 1) handleFile(files[0]);
    else if (files.length > 1) handleFiles(files);
  }

  function onPaste(e: ClipboardEvent) {
    const text = (e.clipboardData?.getData("text/plain") || "").trim();
    if (isLikelyUrl(text)) {
      e.preventDefault();
      startUrlTranscription(text);
    }
  }

  function fmtBytes(b: number): string {
    return b < 1048576 ? `${(b / 1024).toFixed(0)} KB` : `${(b / 1048576).toFixed(1)} MB`;
  }
</script>

<section aria-label="Add audio" class="flex flex-col rounded-2xl border border-border bg-surface">
  <div
    id="drop-zone"
    role="region"
    aria-label="Drop files here"
    ondragover={(e) => {
      e.preventDefault();
      dragging = true;
    }}
    ondragleave={(e) => {
      if (!(e.currentTarget as HTMLElement).contains(e.relatedTarget as Node)) dragging = false;
    }}
    ondrop={onDrop}
    onpaste={onPaste}
    class="relative m-2 flex flex-col items-center gap-3.5 rounded-xl border-2 border-dashed px-6 pt-12 pb-10 text-center transition {dragging
      ? 'border-brand bg-brand-muted'
      : 'border-border-strong'}"
  >
    <input bind:this={fileInput} id="file-input" type="file" class="hidden" multiple onchange={onFileInputChange} />
    <input bind:this={folderInput} id="folder-input" type="file" class="hidden" webkitdirectory onchange={onFolderInputChange} />

    {#if !jobState.selectedFile}
      <svg class="h-8 w-8 text-brand" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V4M7.5 8.5 12 4l4.5 4.5M5 15v3a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-3" /></svg>
      <p class="text-lg font-medium">{dragging ? "Drop to add them" : "Drop audio or video files here"}</p>
      <p class="max-w-md text-sm text-ink-muted">MP3, WAV, M4A, OGG, FLAC, OPUS, MP4, MOV or MKV. Add several, or a whole folder, to transcribe them in turn.</p>
      <div class="mt-1.5 flex flex-wrap justify-center gap-2">
        <button type="button" onclick={() => fileInput?.click()} class="h-11 rounded-xl border border-border-strong bg-surface px-4 text-[15px] transition hover:bg-surface-alt">Choose files</button>
        <button id="folder-btn" type="button" onclick={() => folderInput?.click()} class="h-11 rounded-xl px-4 text-[15px] text-ink-muted transition hover:bg-surface-alt hover:text-ink">Choose a folder</button>
      </div>
    {:else}
      <div id="file-info" class="flex items-center gap-3 py-4">
        <svg class="h-8 w-8 text-brand" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V6l10-2v12" /><circle cx="6.5" cy="18" r="2.5" /><circle cx="16.5" cy="16" r="2.5" /></svg>
        <div class="text-left">
          <p id="file-name" class="text-[15px] font-medium">{jobState.selectedFile.name}</p>
          <p id="file-size" class="text-sm text-ink-muted">{fmtBytes(jobState.selectedFile.size)}</p>
        </div>
        <button id="clear-file-btn" type="button" onclick={() => clearFile()} class="ml-2 h-9 rounded-lg px-3 text-sm text-ink-muted transition hover:bg-surface-alt hover:text-ink">Remove</button>
      </div>
    {/if}
  </div>

  <form class="flex flex-col gap-1.5 px-4 pt-2 pb-5" onsubmit={onLinkSubmit}>
    <label class="flex h-11 items-center gap-2 rounded-xl border border-border-strong pr-1.5 pl-3.5 focus-within:border-brand">
      <span class="sr-only">Video link</span>
      <svg class="h-4 w-4 shrink-0 text-ink-muted" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1" /><path d="M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1" /></svg>
      <input
        id="url-input"
        type="url"
        bind:value={linkValue}
        placeholder="Or paste a YouTube, Vimeo, TikTok, Instagram, X or Twitch link"
        class="min-w-0 flex-1 bg-transparent text-[15px] outline-none placeholder:text-ink-muted"
      />
      <button id="paste-link-btn" type="submit" class="h-8 rounded-lg bg-selected px-3 text-sm transition hover:bg-border">Fetch</button>
    </label>
    {#if linkError}<p class="text-sm text-danger">{linkError}</p>{/if}
  </form>
</section>
