<script lang="ts">
  import {
    askOnScreen,
    BoardError,
    hookSetup,
    type AgentCard,
    type AgentStatus,
    type AgentTool,
    type MockAgentCard,
    type MockBoard,
  } from "@dachshund70/host-lib";

  import { app, type BoardSession } from "../app-state.svelte.ts";
  import InfoTip from "./InfoTip.svelte";

  let { session }: { session: BoardSession } = $props();

  const board = $derived(session.board);
  /** A demo board: its screen is simulated here, with buttons to answer. */
  const mock = $derived("answerAgentCard" in board ? (board as unknown as MockBoard) : null);

  let status = $state<AgentStatus | null>(null);
  let tool = $state<AgentTool>("claude");
  let sending = $state(false);
  let mockCards = $state<MockAgentCard[]>([]);

  const TOOLS: { id: AgentTool; label: string; note: string }[] = [
    {
      id: "claude",
      label: "Claude Code",
      note: "Approvals (with Always allow), questions with up to four options, and a note when Claude finishes or waits for you.",
    },
    {
      id: "codex",
      label: "Codex",
      note: "Approvals (Allow or Deny) and a note when Codex finishes. Trust the hooks once with /hooks.",
    },
    {
      id: "antigravity",
      label: "Antigravity",
      note: "Approvals for terminal commands and a note when the agent stops. Works in the app, CLI and IDE.",
    },
  ];

  const setup = $derived(hookSetup(tool));
  const toolNote = $derived(TOOLS.find((t) => t.id === tool)!.note);

  async function refresh(): Promise<void> {
    try {
      status = (await board.getAgentStatus?.()) ?? null;
    } catch (err) {
      if (!(err instanceof BoardError && (err.code === "disconnected" || err.code === "unreachable"))) status = null;
    }
  }

  $effect(() => {
    void board;
    void refresh();
    const timer = setInterval(() => void refresh(), 2000);
    const stop = mock?.onAgentCards((cards) => (mockCards = cards));
    if (mock) mockCards = mock.agentCards();
    return () => {
      clearInterval(timer);
      stop?.();
    };
  });

  const SAMPLES: Record<string, AgentCard> = {
    approve: {
      source: "claude",
      kind: "approve",
      title: "Run this command?",
      detail: "dachshund70 • Bash",
      body: "npm test -- --watch=false",
      info: "Why: Run the tests before pushing\nFolder: ~/code/dachshund70\nTool: Bash",
      code: true,
      options: ["Allow", "Always allow", "Deny"],
      timeoutS: 30,
    },
    choice: {
      source: "codex",
      kind: "choice",
      title: "Which test runner?",
      detail: "dachshund70 • question",
      body: "The app has no test runner yet. Which one should I set up?",
      options: ["node:test", "Vitest", "Jest"],
      timeoutS: 30,
    },
    danger: {
      source: "antigravity",
      kind: "approve",
      title: "Run this command?",
      detail: "website • run_command",
      body: "rm -rf dist && git push --force",
      info: "Why: Clean the build and publish the site\nFolder: ~/code/website\nTool: run_command",
      code: true,
      danger: true,
      selected: 1,
      timeoutS: 30,
    },
    notify: { source: "claude", kind: "notify", title: "Claude finished", detail: "dachshund70", timeoutS: 10 },
  };

  async function send(name: keyof typeof SAMPLES): Promise<void> {
    sending = true;
    try {
      const outcome = await askOnScreen(board, SAMPLES[name]!);
      if (SAMPLES[name]!.kind === "notify") app.notify("Sent to the screen.", "success");
      else if (outcome.answered) app.notify(`Answered on the keyboard: ${outcome.option}`, "success");
      else if (outcome.reason === "unavailable") app.notify("The screen didn't take the card. Are AI cards switched on?", "error");
      else app.notify(outcome.reason === "dismissed" ? "Sent back to the computer." : "No answer in time.", "info");
    } finally {
      sending = false;
      await refresh();
    }
  }

  async function copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(setup.json);
      app.notify("Copied.", "success");
    } catch {
      app.notify("Couldn't copy; select the text instead.", "error");
    }
  }
</script>

<section class="agent">
  <div class="intro">
    <h2>AI tools</h2>
    <p>
      Approve or deny what a coding agent wants to do, and pick from its questions, on the keyboard's screen. Tap the
      card, or turn the knob and press a key mapped to <strong>Screen OK</strong>. Anything you don't answer goes back to
      the computer's own prompt.
      <InfoTip id="agentCards" />
    </p>
    {#if status}
      <p class="status" class:off={!status.enabled}>
        {status.enabled ? "AI cards are on" : "AI cards are switched off on the screen (Settings tab)"} ·
        {status.pending} waiting
      </p>
    {/if}
  </div>

  <div class="card">
    <h3>Try a card</h3>
    <div class="row">
      <button class="btn" disabled={sending} onclick={() => send("approve")}>Approval</button>
      <button class="btn" disabled={sending} onclick={() => send("choice")}>Question</button>
      <button class="btn" disabled={sending} onclick={() => send("danger")}>Risky command</button>
      <button class="btn" disabled={sending} onclick={() => send("notify")}>Notification</button>
    </div>
    {#if mock}
      <div class="sim">
        <p class="hint">Demo board: answer here as if you tapped its screen.</p>
        {#each mockCards.filter((c) => c.state === "waiting" && c.card.kind !== "notify") as c (c.id)}
          <div class="sim-card" class:danger={c.card.danger}>
            <strong>{c.card.title}</strong>
            {#if c.card.body}<code>{c.card.body}</code>{/if}
            <div class="row">
              {#each c.card.options as option, i (i)}
                <button class="btn small" onclick={() => mock!.answerAgentCard(c.id, i)}>{option}</button>
              {/each}
              <button class="btn small ghost" onclick={() => mock!.answerAgentCard(c.id, "dismiss")}>On my computer</button>
            </div>
          </div>
        {:else}
          <p class="hint">No card waiting.</p>
        {/each}
      </div>
    {/if}
  </div>

  <div class="card">
    <h3>Connect a tool</h3>
    <div class="row" role="tablist" aria-label="AI tool">
      {#each TOOLS as t (t.id)}
        <button role="tab" aria-selected={tool === t.id} class="chip" class:active={tool === t.id} onclick={() => (tool = t.id)}>
          {t.label}
        </button>
      {/each}
    </div>
    <p class="hint">{toolNote}</p>
    <ol>
      <li>
        Install the bridge once, from the repo:
        <code class="block">cd host-lib && npm ci && npm install --no-save node-hid && npm run build && npm link</code>
      </li>
      <li>Add this to <code>{setup.file}</code> (merge it with any hooks already there):</li>
    </ol>
    <pre>{setup.json}</pre>
    <div class="row">
      <button class="btn small" onclick={copy}>Copy</button>
    </div>
  </div>
</section>

<style>
  .agent {
    display: flex;
    flex-direction: column;
    gap: 16px;
    max-width: 760px;
  }

  h2 {
    margin: 0 0 4px;
  }

  h3 {
    margin: 0 0 10px;
    font-size: 15px;
  }

  .intro p {
    margin: 0;
    color: var(--text-muted);
  }

  .status {
    margin-top: 8px !important;
    color: var(--sage, var(--text)) !important;
    font-weight: 600;
  }

  .status.off {
    color: var(--ochre) !important;
  }

  .card {
    padding: 14px 16px;
    border: 1px solid var(--border);
    border-radius: var(--radius);
    background: var(--surface);
  }

  .row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .hint {
    margin: 10px 0 6px;
    color: var(--text-muted);
    font-size: 13px;
  }

  .chip {
    padding: 4px 12px;
    border: 1px solid var(--border-strong);
    border-radius: 999px;
    background: transparent;
    color: var(--text);
    cursor: pointer;
  }

  .chip.active {
    background: var(--accent);
    border-color: var(--accent);
    color: var(--on-accent, #fff);
  }

  ol {
    margin: 8px 0;
    padding-left: 20px;
    font-size: 13px;
  }

  code {
    font-family: "JetBrains Mono", ui-monospace, monospace;
    font-size: 12px;
  }

  code.block {
    display: block;
    margin: 4px 0 8px;
    padding: 6px 8px;
    border-radius: 6px;
    background: var(--surface-2);
    overflow-x: auto;
  }

  pre {
    margin: 0 0 8px;
    padding: 10px 12px;
    max-height: 280px;
    overflow: auto;
    border-radius: 8px;
    background: var(--surface-2);
    font-family: "JetBrains Mono", ui-monospace, monospace;
    font-size: 12px;
  }

  .sim {
    margin-top: 12px;
    padding-top: 4px;
    border-top: 1px dashed var(--border-strong);
  }

  .sim-card {
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 6px;
    padding: 10px;
    border-radius: 8px;
    background: var(--surface-2);
    border-left: 4px solid var(--accent);
  }

  .sim-card.danger {
    border-left-color: var(--danger, #b3261e);
  }
</style>
