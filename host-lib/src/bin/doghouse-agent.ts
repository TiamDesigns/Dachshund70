#!/usr/bin/env node
/**
 * doghouse-agent: sends coding-agent prompts to the keyboard's screen.
 *
 *   doghouse-agent <claude|codex|antigravity> [event]   run as a hook (JSON on stdin)
 *   doghouse-agent setup <claude|codex|antigravity>     print the hook settings to add
 *   doghouse-agent test [approve|choice|notify]         show a sample card
 *
 * As a hook it prints the decision when the card is answered on the
 * keyboard, and nothing when it isn't (no keyboard, cards off, sent back,
 * timed out), so the agent asks on the computer as usual. It always exits 0.
 * Needs node-hid (npm install -g node-hid next to this package).
 *
 * Environment: DOGHOUSE_AGENT_TIMEOUT (seconds a card stays, default 60,
 * Antigravity 25), DOGHOUSE_AGENT_DEBUG=1 (log to stderr).
 */
import { askOnScreen, type AgentCard, type AgentOutcome } from "../agent.js";
import { hookPlan, hookSetup, type AgentTool } from "../agent-bridge.js";
import { NodeHidBoardManager } from "../node-hid.js";
import type { Board } from "../types.js";

const TOOLS: readonly AgentTool[] = ["claude", "codex", "antigravity"];
const debug = process.env.DOGHOUSE_AGENT_DEBUG === "1";
const log = (...args: unknown[]) => {
  if (debug) console.error("[doghouse-agent]", ...args);
};

async function readStdin(): Promise<string> {
  if (process.stdin.isTTY) return "";
  const chunks: Buffer[] = [];
  for await (const chunk of process.stdin) chunks.push(chunk as Buffer);
  return Buffer.concat(chunks).toString("utf8");
}

/** The first connected board with a screen for cards, within waitMs. */
async function findBoard(manager: NodeHidBoardManager, waitMs = 1500): Promise<Board | null> {
  const pick = () =>
    manager.list().find((b) => b.info.capabilities?.includes("agentCards") && typeof b.showAgentCard === "function") ??
    null;
  await manager.start();
  const deadline = Date.now() + waitMs;
  while (Date.now() < deadline) {
    const board = pick();
    if (board) return board;
    await new Promise((r) => setTimeout(r, 100));
  }
  return pick();
}

async function showCards(cards: AgentCard[]): Promise<AgentOutcome[]> {
  let manager: NodeHidBoardManager;
  try {
    manager = new NodeHidBoardManager();
  } catch (err) {
    log("no node-hid:", err);
    return [];
  }
  const outcomes: AgentOutcome[] = [];
  const abort = new AbortController();
  const stop = () => abort.abort();
  process.once("SIGTERM", stop);
  process.once("SIGINT", stop);
  try {
    const board = await findBoard(manager);
    if (!board) {
      log("no keyboard with a card screen");
      return [];
    }
    for (const card of cards) {
      const outcome = await askOnScreen(board, card, { signal: abort.signal });
      log(card.kind, card.title, "->", outcome);
      outcomes.push(outcome);
      if (card.kind !== "notify" && !outcome.answered) break;
    }
  } catch (err) {
    log("failed:", err);
  } finally {
    await manager.close().catch(() => undefined);
  }
  return outcomes;
}

const SAMPLES: Record<string, AgentCard> = {
  approve: {
    source: "claude",
    kind: "approve",
    title: "Run this command?",
    detail: "dachshund70 • Bash",
    body: "npm test -- --watch=false",
    code: true,
    options: ["Allow", "Always allow", "Deny"],
  },
  choice: {
    source: "codex",
    kind: "choice",
    title: "Which test runner?",
    detail: "dachshund70 • question",
    options: ["node:test", "Vitest", "Jest"],
  },
  notify: { source: "antigravity", kind: "notify", title: "Antigravity finished", detail: "dachshund70" },
};

async function main(): Promise<void> {
  const [cmd, arg] = process.argv.slice(2);
  if (cmd === "setup" && TOOLS.includes(arg as AgentTool)) {
    const { file, json } = hookSetup(arg as AgentTool);
    console.log(`Add this to ${file}:\n\n${json}`);
    return;
  }
  if (cmd === "test") {
    const card = SAMPLES[arg ?? "approve"];
    if (!card) throw new Error(`unknown sample ${arg}`);
    const [outcome] = await showCards([card]);
    console.log(outcome ? JSON.stringify(outcome) : "no keyboard with a card screen found");
    return;
  }
  if (!TOOLS.includes(cmd as AgentTool)) {
    console.error("usage: doghouse-agent <claude|codex|antigravity> [event] | setup <tool> | test [approve|choice|notify]");
    return;
  }
  const text = await readStdin();
  let input: unknown = {};
  try {
    input = text.trim() ? JSON.parse(text) : {};
  } catch {
    log("stdin isn't JSON");
    return;
  }
  const timeout = Number(process.env.DOGHOUSE_AGENT_TIMEOUT);
  const plan = hookPlan(
    cmd as AgentTool,
    input,
    arg,
    Number.isInteger(timeout) && timeout > 0 ? { timeoutS: Math.min(timeout, 600) } : {},
  );
  if (plan.cards.length === 0) return;
  const outcomes = await showCards(plan.cards);
  const out = plan.respond(outcomes);
  if (out !== null) process.stdout.write(out + "\n");
}

main().then(
  () => process.exit(0),
  (err) => {
    log(err);
    process.exit(0); // never block the agent
  },
);
