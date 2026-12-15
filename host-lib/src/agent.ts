/**
 * AI agent cards on the keyboard's screen: notifications, approvals and
 * questions from coding agents (Claude Code, Codex, Antigravity), answered by
 * touch or with the knob. The board can't send on its own, so the computer
 * uploads a card and then polls it until it's answered, sent back or expired
 * (askOnScreen does both).
 *
 * The screen's font has printable ASCII plus a few symbols, so text goes
 * through toScreenText first (Board.showAgentCard does it).
 */

/** Where a card comes from; the screen shows its icon and name. */
export type AgentSource = "other" | "claude" | "codex" | "antigravity";

/**
 * notify: a toast and an Inbox entry, no answer.
 * approve: options[0] allows and the last option denies (two to four options;
 * a third in the middle is usually "Always allow").
 * choice: pick one of two to four options.
 */
export type AgentCardKind = "notify" | "approve" | "choice";

export interface AgentCard {
  source: AgentSource;
  kind: AgentCardKind;
  /** One or two lines, up to 63 bytes. Required. */
  title: string;
  /** One line under the source: the project, the tool. Up to 47 bytes. */
  detail?: string;
  /** The command, file or question text. Up to 383 bytes; a tap shows all of it. */
  body?: string;
  /**
   * Details behind a tap on the card, as "Label: value" lines (Why, Folder,
   * Tool). Up to 255 bytes. Boards without the agentDetails capability skip it.
   */
  info?: string;
  /** Approve: 1-4 (default ["Allow", "Deny"]); choice: 2-4; notify: none. Up to 23 bytes each. */
  options?: string[];
  /** The option highlighted first. Default 0 for a choice, and Allow (0) for an approval. */
  selected?: number;
  /** Warning colours, for a destructive command. */
  danger?: boolean;
  /** Show the body in the monospaced font, as a command. */
  code?: boolean;
  /** Seconds before the card goes back to the computer. Default 60, at most 600. */
  timeoutS?: number;
}

/** A card's state, as agent_poll reports it. */
export type AgentCardState = "unknown" | "waiting" | "answered" | "dismissed" | "expired";

export interface AgentPoll {
  state: AgentCardState;
  /** The option picked, when answered. */
  choice: number;
}

export interface AgentStatus {
  /** False while the user has switched AI cards off on the screen. */
  enabled: boolean;
  /** Approvals and questions waiting for an answer. */
  pending: number;
  /** Cards the screen holds at once. */
  maxCards: number;
}

/** The end of askOnScreen: answered with an option, or no answer from the screen. */
export type AgentOutcome =
  | { answered: true; choice: number; option: string }
  | { answered: false; reason: "dismissed" | "expired" | "lost" | "aborted" | "unavailable" };

/** Byte limits of the card fields on the board (agent.h). */
export const AGENT_LIMITS = { title: 63, detail: 47, body: 383, info: 255, option: 23, options: 4, timeoutS: 600 } as const;

export const AGENT_SOURCES: readonly AgentSource[] = ["other", "claude", "codex", "antigravity"];
export const AGENT_KINDS: readonly AgentCardKind[] = ["notify", "approve", "choice"];
export const AGENT_STATES: readonly AgentCardState[] = ["unknown", "waiting", "answered", "dismissed", "expired"];

/** The screen font's extra glyphs past ASCII. */
const ELLIPSIS = 127;
const MAP: Record<string, string> = {
  "…": "\x7f", // …
  "•": "\x80", // •
  "·": "\x80", // ·
  "°": "\x81", // °
  "→": "\x82", // →
  "‘": "'",
  "’": "'",
  "“": '"',
  "”": '"',
  "–": "-",
  "—": "-",
  "−": "-",
  " ": " ",
  "←": "<-",
  "≤": "<=",
  "≥": ">=",
  "×": "x",
  "✓": "v",
  "✗": "x",
};

/**
 * Text in the screen's character set, at most maxBytes long (cut with an
 * ellipsis). Accents are dropped (é → e), tabs become two spaces, other
 * control characters and anything the font lacks become a space or "?".
 * Newlines stay when keepNewlines is set (the body), else become spaces.
 */
export function toScreenText(text: string, maxBytes: number, keepNewlines = false): Uint8Array {
  let s = text.replace(/\r\n?/g, "\n").replace(/\t/g, "  ");
  if (!keepNewlines) s = s.replace(/\s*\n\s*/g, " ");
  const out: number[] = [];
  for (const ch of s) {
    let mapped = MAP[ch];
    if (mapped === undefined) {
      const code = ch.codePointAt(0)!;
      if (code === 10) mapped = "\n";
      else if (code >= 32 && code < 127) mapped = ch;
      else if (code < 32 || (code >= 127 && code < 160)) mapped = " ";
      else {
        const plain = ch.normalize("NFD").replace(/[̀-ͯ]/g, "");
        mapped = plain.length === 1 && plain.charCodeAt(0) < 127 ? plain : "?";
      }
    }
    for (const c of mapped) out.push(c.charCodeAt(0));
  }
  if (out.length <= maxBytes) return Uint8Array.from(out);
  const cut = out.slice(0, Math.max(0, maxBytes - 1));
  while (cut.length > 0 && cut[cut.length - 1] === 32) cut.pop();
  if (maxBytes > 0) cut.push(ELLIPSIS);
  return Uint8Array.from(cut);
}

/** A card with its defaults filled in, checked against the board's limits. Throws RangeError. */
export function normalizeAgentCard(card: AgentCard): Required<Omit<AgentCard, "detail" | "body" | "info">> & {
  detail: string;
  body: string;
  info: string;
} {
  if (!AGENT_SOURCES.includes(card.source)) throw new RangeError(`unknown source ${card.source}`);
  if (!AGENT_KINDS.includes(card.kind)) throw new RangeError(`unknown kind ${card.kind}`);
  if (!card.title.trim()) throw new RangeError("a card needs a title");
  let options = card.options ?? (card.kind === "approve" ? ["Allow", "Deny"] : []);
  if (card.kind === "notify") options = [];
  const min = card.kind === "notify" ? 0 : card.kind === "approve" ? 1 : 2;
  if (options.length < min || options.length > AGENT_LIMITS.options) {
    throw new RangeError(`a ${card.kind} card takes ${min}-${AGENT_LIMITS.options} options, not ${options.length}`);
  }
  if (options.some((o) => !o.trim())) throw new RangeError("an option is empty");
  const selected = card.selected ?? 0;
  if (!Number.isInteger(selected) || selected < 0 || (options.length > 0 && selected >= options.length)) {
    throw new RangeError(`selected ${selected} is past the options`);
  }
  const timeoutS = card.timeoutS ?? 60;
  if (!Number.isInteger(timeoutS) || timeoutS < 1 || timeoutS > AGENT_LIMITS.timeoutS) {
    throw new RangeError(`timeout ${timeoutS} s out of range (1-${AGENT_LIMITS.timeoutS})`);
  }
  return {
    source: card.source,
    kind: card.kind,
    title: card.title,
    detail: card.detail ?? "",
    body: card.body ?? "",
    info: card.info ?? "",
    options,
    selected: options.length > 0 ? selected : 0,
    danger: card.danger ?? false,
    code: card.code ?? false,
    timeoutS,
  };
}

/** The board calls askOnScreen needs (Board's optional agent methods). */
export interface AgentScreen {
  showAgentCard?(card: AgentCard, id?: number): Promise<number>;
  pollAgentCard?(id: number): Promise<AgentPoll>;
  cancelAgentCard?(id: number): Promise<void>;
}

export interface AskOptions {
  /** How often to poll. Default 150 ms. */
  pollMs?: number;
  /** Stops waiting and takes the card off the screen. */
  signal?: AbortSignal;
  /** The host's id for the card; a fresh one by default. */
  id?: number;
}

let nextId = Math.floor(Math.random() * 0x8000);

/** A fresh card id (0-65534). */
export function newAgentCardId(): number {
  nextId = (nextId + 1) % 0xffff;
  return nextId;
}

const sleep = (ms: number, signal?: AbortSignal) =>
  new Promise<void>((resolve) => {
    if (signal?.aborted) return resolve();
    const timer = setTimeout(done, ms);
    function done() {
      clearTimeout(timer);
      signal?.removeEventListener("abort", done);
      resolve();
    }
    signal?.addEventListener("abort", done, { once: true });
  });

/**
 * Show a card and wait for its answer. A notification resolves as soon as
 * it's up. Resolves (never throws for a board error) with answered: false when
 * the screen can't take the card, the user sent it back or let it expire, or
 * the board went away, so the caller falls back to the computer's own prompt.
 */
export async function askOnScreen(board: AgentScreen, card: AgentCard, options: AskOptions = {}): Promise<AgentOutcome> {
  if (!board.showAgentCard || !board.pollAgentCard) return { answered: false, reason: "unavailable" };
  const normal = normalizeAgentCard(card);
  let id: number;
  try {
    id = await board.showAgentCard(normal, options.id);
  } catch {
    return { answered: false, reason: "unavailable" };
  }
  if (normal.kind === "notify") return { answered: false, reason: "dismissed" };
  const pollMs = options.pollMs ?? 150;
  // A little past the card's own timeout, in case the board's clock and ours drift.
  const deadline = Date.now() + normal.timeoutS * 1000 + 5000;
  let failures = 0;
  while (!options.signal?.aborted) {
    await sleep(pollMs, options.signal);
    if (options.signal?.aborted) break;
    let poll: AgentPoll;
    try {
      poll = await board.pollAgentCard(id);
      failures = 0;
    } catch {
      if (++failures >= 5) return { answered: false, reason: "lost" };
      continue;
    }
    if (poll.state === "answered") {
      return { answered: true, choice: poll.choice, option: normal.options[poll.choice] ?? "" };
    }
    if (poll.state === "dismissed" || poll.state === "expired") return { answered: false, reason: poll.state };
    if (poll.state === "unknown") return { answered: false, reason: "lost" };
    if (Date.now() > deadline) break;
  }
  await board.cancelAgentCard?.(id).catch(() => undefined);
  return { answered: false, reason: options.signal?.aborted ? "aborted" : "expired" };
}
