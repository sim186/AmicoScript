import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  closeCommandPalette, onPaletteInput, openCommandPalette, paletteState,
} from "./commandPalette.svelte";

vi.mock("./session.svelte", () => ({ switchTab: vi.fn() }));
vi.mock("./consoleLog.svelte", () => ({ clientLog: vi.fn() }));
vi.mock("./commands", () => ({
  listCommands: () => [{ title: "Copy URL", section: "App", run: () => {} }],
  commandHaystack: (command: { title: string }) => command.title,
}));

const fetchMock = vi.fn();
const tick = (ms = 180) => vi.advanceTimersByTimeAsync(ms);
const hits = (id: string) => [{ kind: "title", title: id, filename: id, recording_id: id }];
const visible = () => paletteState.rows.filter((row) => row.type === "recording").map((row) => row.id);

function delayResponseBody() {
  let resolve!: (value: ReturnType<typeof hits>) => void;
  const body = new Promise<ReturnType<typeof hits>>((done) => { resolve = done; });
  fetchMock.mockResolvedValueOnce({ ok: true, json: () => body });
  return async (id: string) => { resolve(hits(id)); await tick(0); };
}

beforeEach(() => {
  vi.useFakeTimers();
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  closeCommandPalette();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

it("clears old results immediately, even when typing A → B → A before the debounce", async () => {
  const a = delayResponseBody();
  openCommandPalette("@a");
  await tick();
  await a("old a");
  expect(visible()).toEqual(["old a"]);
  onPaletteInput("@b");
  expect(visible()).toEqual([]);
  onPaletteInput("@a");
  expect(visible()).toEqual([]);
  expect(paletteState.rows.find((row) => row.type === "search-all")?.query).toBe("a");
  await tick(179);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  const fresh = delayResponseBody();
  await tick(1);
  await fresh("new a");
  expect(visible()).toEqual(["new a"]);
});

it.each(["during debounce", "during newer request", "after newer results"])(
  "ignores a stale response body %s",
  async (timing) => {
    const old = delayResponseBody();
    openCommandPalette("@old");
    await tick();
    onPaletteInput("@new");
    const fresh = delayResponseBody();
    if (timing !== "during debounce") await tick();
    if (timing === "after newer results") await fresh("new");
    await old("old");
    expect(visible()).toEqual(timing === "after newer results" ? ["new"] : []);
    expect(paletteState.searching).toBe(timing === "during newer request");
    if (timing === "during debounce") await tick();
    await fresh("new");
    expect(visible()).toEqual(["new"]);
    expect(paletteState.searching).toBe(false);
  },
);

it.each(["", "/copy"])("does not keep remote activity for %j", async (query) => {
  const old = delayResponseBody();
  openCommandPalette("@old");
  await tick();
  expect(paletteState.searching).toBe(true);
  onPaletteInput(query);
  expect(paletteState.searching).toBe(false);
  await old("old");
  await tick();
  expect(visible()).toEqual([]);
  expect(fetchMock).toHaveBeenCalledTimes(1);
  expect(paletteState.rows.some((row) => row.title === "Copy URL")).toBe(true);
});

it("cannot publish a response from before a close and reopen with the same query", async () => {
  const old = delayResponseBody();
  openCommandPalette("@same");
  await tick();
  closeCommandPalette();
  expect(paletteState.searching).toBe(false);
  const fresh = delayResponseBody();
  openCommandPalette("@same");
  await tick();
  await old("old");
  expect(paletteState.searching).toBe(true);
  expect(visible()).toEqual([]);
  await fresh("fresh");
  expect(visible()).toEqual(["fresh"]);
});
