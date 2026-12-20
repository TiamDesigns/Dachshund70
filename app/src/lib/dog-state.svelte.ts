import { DEFAULT_DOG_STYLE, sanitizeDogStyle, type DogStyle } from "./dog.ts";

const STORAGE_KEY = "doghouse.mascots.v1";

function loadStored(): Record<string, DogStyle> {
  try {
    if (typeof localStorage === "undefined") return {};
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw) as Record<string, Partial<DogStyle>>;
    if (!parsed || typeof parsed !== "object") return {};
    const out: Record<string, DogStyle> = {};
    for (const [k, v] of Object.entries(parsed)) {
      out[k] = sanitizeDogStyle(v);
    }
    return out;
  } catch {
    return {};
  }
}

function saveStored(styles: Record<string, DogStyle>) {
  try {
    if (typeof localStorage === "undefined") return;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(styles));
  } catch {
    // Ignore storage quota or private browsing errors.
  }
}

let styles = $state<Record<string, DogStyle>>(loadStored());

export const dogStore = {
  get(boardId: string): DogStyle {
    return styles[boardId] ?? DEFAULT_DOG_STYLE;
  },
  set(boardId: string, patch: Partial<DogStyle>) {
    const next = sanitizeDogStyle({ ...this.get(boardId), ...patch });
    styles = { ...styles, [boardId]: next };
    saveStored(styles);
  },
  reset(boardId: string) {
    const copy = { ...styles };
    delete copy[boardId];
    styles = copy;
    saveStored(styles);
  },
};
