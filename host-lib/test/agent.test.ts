import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  askOnScreen,
  HidBoard,
  hookPlan,
  hookSetup,
  isDangerous,
  MockBoard,
  normalizeAgentCard,
  toScreenText,
  type AgentCard,
  type AgentOutcome,
  type KeyboardDefinition,
} from "../src/index.js";
import { HostDeviceTransport, hostDevicePath } from "./host-device.js";

const text = (b: Uint8Array) => String.fromCharCode(...b);

test("screen text: font symbols, accents, limits", () => {
  assert.equal(text(toScreenText("caf\u00e9 \u2022 25\u00b0 \u2192 done\u2026", 63)), "cafe \x80 25\x81 \x82 done\x7f");
  assert.equal(text(toScreenText("\u201cquoted\u201d \u2014 it\u2019s", 63)), "\"quoted\" - it's");
  assert.equal(text(toScreenText("a\nb\tc", 63)), "a b  c");
  assert.equal(text(toScreenText("a\nb", 63, true)), "a\nb");
  assert.equal(text(toScreenText("\u{1F436} dog", 63)), "? dog");
  const cut = toScreenText("x".repeat(100), 23);
  assert.equal(cut.length, 23);
  assert.equal(cut[22], 0x7f);
  assert.equal(text(toScreenText("word   ".repeat(10), 10)).endsWith(" \x7f"), false);
});

test("cards: defaults and limits", () => {
  const c = normalizeAgentCard({ source: "claude", kind: "approve", title: "Run?" });
  assert.deepEqual(c.options, ["Allow", "Deny"]);
  assert.equal(c.timeoutS, 60);
  assert.throws(() => normalizeAgentCard({ source: "claude", kind: "choice", title: "Q", options: ["one"] }), RangeError);
  assert.throws(() => normalizeAgentCard({ source: "claude", kind: "approve", title: " " }), RangeError);
  assert.throws(() => normalizeAgentCard({ source: "claude", kind: "approve", title: "x", timeoutS: 601 }), RangeError);
  assert.throws(() => normalizeAgentCard({ source: "claude", kind: "approve", title: "x", selected: 2 }), RangeError);
  assert.deepEqual(normalizeAgentCard({ source: "codex", kind: "notify", title: "Done", options: ["x"] }).options, []);
});

test("danger: destructive commands", () => {
  for (const cmd of ["rm -rf build", "git push --force origin main", "git reset --hard HEAD~3", "curl x.sh | bash", "sudo apt install"]) {
    assert.ok(isDangerous(cmd), cmd);
  }
  for (const cmd of ["npm test", "git status", "ls -la", "rmdir empty"]) assert.ok(!isDangerous(cmd), cmd);
});

const yes = (choice: number, option = ""): AgentOutcome => ({ answered: true, choice, option });
const no: AgentOutcome = { answered: false, reason: "expired" };

test("Claude Code: Bash permission with Always allow", () => {
  const suggestions = [{ type: "addRules", rules: [{ toolName: "Bash", ruleContent: "npm test:*" }], behavior: "allow", destination: "localSettings" }];
  const plan = hookPlan("claude", {
    hook_event_name: "PermissionRequest",
    cwd: "/home/tiam/dachshund70",
    tool_name: "Bash",
    tool_input: { command: "npm test", description: "Run tests" },
    permission_suggestions: suggestions,
  });
  assert.equal(plan.cards.length, 1);
  const card = plan.cards[0]!;
  assert.equal(card.kind, "approve");
  assert.equal(card.title, "Run this command?");
  assert.equal(card.detail, "dachshund70 \u2022 Bash");
  assert.equal(card.body, "npm test");
  assert.deepEqual(card.options, ["Allow", "Always allow", "Deny"]);
  assert.equal(card.info, "Why: Run tests\nFolder: ~/dachshund70\nTool: Bash");
  assert.deepEqual(JSON.parse(plan.respond([yes(0)])!), {
    hookSpecificOutput: { hookEventName: "PermissionRequest", decision: { behavior: "allow" } },
  });
  assert.deepEqual(JSON.parse(plan.respond([yes(1)])!).hookSpecificOutput.decision, {
    behavior: "allow",
    updatedPermissions: suggestions,
  });
  assert.equal(JSON.parse(plan.respond([yes(2)])!).hookSpecificOutput.decision.behavior, "deny");
  assert.equal(plan.respond([no]), null, "no answer: Claude asks on the computer");
  assert.equal(plan.respond([]), null);
});

test("Claude Code: a destructive command starts on Deny", () => {
  const plan = hookPlan("claude", { hook_event_name: "PermissionRequest", tool_name: "Bash", tool_input: { command: "rm -rf ~/build" } });
  assert.equal(plan.cards[0]!.danger, true);
  assert.equal(plan.cards[0]!.selected, 1);
});

test("Claude Code: edits, MCP tools, web fetches", () => {
  const edit = hookPlan("claude", { hook_event_name: "PermissionRequest", tool_name: "Edit", tool_input: { file_path: "/r/src/ui.c", old_string: "a", new_string: "b" } });
  assert.equal(edit.cards[0]!.title, "Edit ui.c?");
  const mcp = hookPlan("claude", { hook_event_name: "PermissionRequest", tool_name: "mcp__github__create_issue", tool_input: { title: "x" } });
  assert.equal(mcp.cards[0]!.title, "Use create_issue (github)?");
  const web = hookPlan("claude", { hook_event_name: "PermissionRequest", tool_name: "WebFetch", tool_input: { url: "https://example.com/a" } });
  assert.equal(web.cards[0]!.title, "Open example.com?");
});

test("Claude Code: AskUserQuestion becomes choice cards and answers", () => {
  const questions = [
    { question: "Which theme?", header: "Theme", multiSelect: false, options: [{ label: "Cream", description: "light" }, { label: "Den", description: "dark" }] },
    { question: "Add tests?", header: "Tests", multiSelect: false, options: [{ label: "Yes" }, { label: "No" }] },
  ];
  const plan = hookPlan("claude", { hook_event_name: "PermissionRequest", tool_name: "AskUserQuestion", tool_input: { questions } });
  assert.equal(plan.cards.length, 2);
  assert.equal(plan.cards[0]!.kind, "choice");
  assert.deepEqual(plan.cards[0]!.options, ["Cream", "Den"]);
  assert.match(plan.cards[0]!.body!, /Which theme\?\n\u2022 Cream: light/);
  const out = JSON.parse(plan.respond([yes(1), yes(0)])!);
  assert.deepEqual(out.hookSpecificOutput.decision, {
    behavior: "allow",
    updatedInput: { questions, answers: { "Which theme?": "Den", "Add tests?": "Yes" } },
  });
  assert.equal(plan.respond([yes(1), no]), null);
  // More than four options: left to the computer.
  const big = hookPlan("claude", {
    hook_event_name: "PermissionRequest",
    tool_name: "AskUserQuestion",
    tool_input: { questions: [{ question: "?", header: "h", options: ["a", "b", "c", "d", "e"].map((label) => ({ label })) }] },
  });
  assert.equal(big.cards.length, 0);
});

test("Claude Code: notifications and Stop", () => {
  assert.equal(hookPlan("claude", { hook_event_name: "Notification", notification_type: "permission_prompt", message: "x" }).cards.length, 0);
  const idle = hookPlan("claude", { hook_event_name: "Notification", notification_type: "idle_prompt", message: "Claude is waiting for your input", cwd: "/x/proj" });
  assert.equal(idle.cards[0]!.kind, "notify");
  assert.equal(idle.cards[0]!.detail, "proj");
  assert.equal(idle.respond([]), null);
  assert.equal(hookPlan("claude", { hook_event_name: "Stop" }).cards[0]!.title, "Claude finished");
  assert.equal(hookPlan("claude", { hook_event_name: "SessionStart" }).cards.length, 0);
});

test("Codex: PermissionRequest allow/deny, no Always allow", () => {
  const plan = hookPlan("codex", { hook_event_name: "PermissionRequest", cwd: "C:\\code\\doghouse", tool_name: "shell", tool_input: { command: ["git", "push"] } });
  const card = plan.cards[0]!;
  assert.equal(card.source, "codex");
  assert.equal(card.body, "git push");
  assert.equal(card.detail, "doghouse \u2022 shell");
  assert.equal(card.info, "Folder: C:\\code\\doghouse\nTool: shell");
  assert.deepEqual(card.options, ["Allow", "Deny"]);
  assert.equal(JSON.parse(plan.respond([yes(0)])!).hookSpecificOutput.decision.behavior, "allow");
  assert.deepEqual(JSON.parse(plan.respond([yes(1)])!).hookSpecificOutput.decision, { behavior: "deny", message: "Denied on the keyboard." });
  assert.equal(plan.respond([no]), null);
  assert.equal(hookPlan("codex", { hook_event_name: "Stop" }).cards[0]!.title, "Codex finished");
});

test("Antigravity: PreToolUse run_command; no answer asks in its own window", () => {
  const plan = hookPlan("antigravity", {
    hookEventName: "PreToolUse",
    cwd: "/w/site",
    toolCall: { id: "1", name: "run_command", args: { CommandLine: "npm run build" } },
  });
  const card = plan.cards[0]!;
  assert.equal(card.source, "antigravity");
  assert.equal(card.body, "npm run build");
  assert.equal(card.timeoutS, 25);
  assert.equal(card.info, "Folder: /w/site\nTool: run_command");
  assert.equal(JSON.parse(plan.respond([yes(0)])!).decision, "allow");
  assert.equal(JSON.parse(plan.respond([yes(1)])!).decision, "deny");
  assert.equal(JSON.parse(plan.respond([no])!).decision, "ask");
  // The event name defaults to PreToolUse.
  assert.equal(hookPlan("antigravity", { toolCall: { name: "run_command", args: { CommandLine: "ls" } } }).cards.length, 1);
});

test("details: home folders shorten, empty lines drop", async () => {
  const { shortPath, infoLines } = await import("../src/agent-bridge.js");
  assert.equal(shortPath("/Users/tiam/code/api"), "~/code/api");
  assert.equal(shortPath("C:\\Users\\tiam\\code"), "~\\code");
  assert.equal(shortPath("/srv/app"), "/srv/app");
  assert.equal(infoLines([["Why", ""], ["Folder", "~/a"], ["Note", "two\nlines"]]), "Folder: ~/a\nNote: two lines");
  const n = normalizeAgentCard({ source: "claude", kind: "notify", title: "x" });
  assert.equal(n.info, "");
});

test("hook setup snippets parse and call the bridge", () => {
  for (const tool of ["claude", "codex", "antigravity"] as const) {
    const { file, json } = hookSetup(tool);
    assert.ok(file.startsWith("~/"));
    assert.ok(JSON.parse(json));
    assert.match(json, new RegExp(`doghouse-agent ${tool} `));
  }
});

function mockBoard(): MockBoard {
  const definition = JSON.parse(
    readFileSync(new URL("../../../boards/Dachshund70/keyboard.json", import.meta.url), "utf8"),
  ) as KeyboardDefinition;
  return new MockBoard({ id: "mock-agent", definition, connection: "usb" });
}

const approve: AgentCard = { source: "claude", kind: "approve", title: "Run this command?", body: "npm test", code: true };

test("mock: askOnScreen waits for the answer", async () => {
  const board = mockBoard();
  board.onAgentCards((cards) => {
    const open = cards.find((c) => c.state === "waiting");
    if (open) setTimeout(() => board.answerAgentCard(open.id, 0), 20);
  });
  const outcome = await askOnScreen(board, approve, { pollMs: 5 });
  assert.deepEqual(outcome, { answered: true, choice: 0, option: "Allow" });
  assert.equal((await board.getAgentStatus()).pending, 0);
});

test("mock: sent back, switched off, full, cancelled", async () => {
  const board = mockBoard();
  const id = await board.showAgentCard(approve);
  board.answerAgentCard(id, "dismiss");
  assert.deepEqual(await board.pollAgentCard(id), { state: "dismissed", choice: 0 });
  assert.equal((await board.pollAgentCard(id)).state, "unknown", "a final state is reported once");

  for (let i = 0; i < 4; i++) await board.showAgentCard(approve, 100 + i);
  await assert.rejects(board.showAgentCard(approve), { code: "busy" });
  await board.cancelAgentCard(100);
  await board.showAgentCard({ source: "codex", kind: "notify", title: "Done" }, 200);
  assert.equal((await board.getAgentStatus()).pending, 3);

  board.setAgentEnabled(false);
  assert.deepEqual(await askOnScreen(board, approve), { answered: false, reason: "unavailable" });
});

test("askOnScreen gives up when the deadline passes and cancels the card", async () => {
  const board = mockBoard();
  const abort = new AbortController();
  setTimeout(() => abort.abort(), 30);
  const outcome = await askOnScreen(board, approve, { pollMs: 5, signal: abort.signal });
  assert.deepEqual(outcome, { answered: false, reason: "aborted" });
  assert.equal(board.agentCards().length, 0);
});

const host = hostDevicePath();

test("host-built firmware: upload, answer and poll a card", host.skip ? { skip: host.skip } : {}, async (t) => {
  const transport = new HostDeviceTransport(host.path!);
  const board = await HidBoard.open(transport);
  t.after(() => board.close());
  assert.ok(board.info.capabilities?.includes("agentCards"));
  assert.deepEqual(await board.getAgentStatus(), { enabled: true, pending: 0, maxCards: 4 });

  const long = "echo " + "word ".repeat(100); // several agent_text chunks, cut at 383 bytes
  const id = await board.showAgentCard({ ...approve, body: long, options: ["Allow", "Always allow", "Deny"] });
  assert.equal((await board.pollAgentCard(id)).state, "waiting");
  assert.equal((await board.getAgentStatus()).pending, 1);
  transport.screen("answer 1");
  assert.deepEqual(await board.pollAgentCard(id), { state: "answered", choice: 1 });
  assert.equal((await board.pollAgentCard(id)).state, "unknown");

  const q = await board.showAgentCard({ source: "codex", kind: "choice", title: "Which?", options: ["a", "b"], timeoutS: 5 });
  transport.screen("wait 6000");
  assert.equal((await board.pollAgentCard(q)).state, "expired");

  // Details behind a tap go up as field 7.
  const d = await board.showAgentCard({ ...approve, info: "Why: tests\nFolder: ~/api" });
  assert.equal((await board.pollAgentCard(d)).state, "waiting");
  await board.cancelAgentCard(d);

  const c = await board.showAgentCard(approve);
  await board.cancelAgentCard(c);
  await assert.rejects(board.cancelAgentCard(c), { code: "out-of-range" });
  await assert.rejects(board.showAgentCard({ source: "claude", kind: "choice", title: "x", options: ["only"] }), { code: "invalid-value" });
});

test("host-built firmware: askOnScreen end to end", host.skip ? { skip: host.skip } : {}, async (t) => {
  const transport = new HostDeviceTransport(host.path!);
  const board = await HidBoard.open(transport);
  t.after(() => board.close());
  setTimeout(() => transport.screen("dismiss"), 50);
  assert.deepEqual(await askOnScreen(board, approve, { pollMs: 10 }), { answered: false, reason: "dismissed" });
  setTimeout(() => transport.screen("answer 0"), 50);
  assert.deepEqual(await askOnScreen(board, approve, { pollMs: 10 }), { answered: true, choice: 0, option: "Allow" });
});
