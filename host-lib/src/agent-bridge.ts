/**
 * Coding-agent hooks to keyboard screen cards, and the answers back to hook
 * output. Pure functions: the doghouse-agent command (bin/doghouse-agent.ts)
 * reads the hook's JSON from stdin, shows the cards with askOnScreen and
 * prints what respond() returns.
 *
 * respond() returning null means "no decision": the command prints nothing,
 * and the agent shows its own prompt on the computer as if no hook ran. That
 * is what happens when the screen can't take the card, the user sends it back
 * or lets it expire, or the keyboard isn't plugged in.
 *
 * Hook formats (December 2026):
 * - Claude Code: PermissionRequest (answer allow/deny; AskUserQuestion is
 *   answered through updatedInput), Notification and Stop (notify only).
 *   https://code.claude.com/docs/en/hooks
 * - Codex: PermissionRequest (allow/deny), Stop (notify).
 *   https://developers.openai.com/codex/hooks
 * - Antigravity: PreToolUse (allow/deny/ask), Stop (notify).
 *   https://antigravity.google/docs/hooks
 */
import type { AgentCard, AgentOutcome, AgentSource } from "./agent.js";

export type AgentTool = "claude" | "codex" | "antigravity";

export interface HookPlan {
  /** Shown one after another; an unanswered one stops the rest. */
  cards: AgentCard[];
  /** The hook's stdout for the outcomes (one per card shown), or null for no decision. */
  respond(outcomes: AgentOutcome[]): string | null;
}

export interface BridgeOptions {
  /** Seconds each card stays up. Default 60 (Antigravity 25: its hooks time out sooner). */
  timeoutS?: number;
}

type Json = Record<string, unknown>;

const str = (v: unknown): string => (typeof v === "string" ? v : v === undefined || v === null ? "" : JSON.stringify(v));
const obj = (v: unknown): Json => (v && typeof v === "object" && !Array.isArray(v) ? (v as Json) : {});

/** The last path component, for the card's detail line. */
export function baseName(path: string): string {
  const parts = path.split(/[\\/]+/).filter(Boolean);
  return parts[parts.length - 1] ?? "";
}

const DANGER = [
  /\brm\s+(-[a-z]*[rf][a-z]*\s+)+/i,
  /\bgit\s+push\b.*(--force\b|\s-f\b)/i,
  /\bgit\s+reset\s+--hard\b/i,
  /\bgit\s+clean\s+-[a-z]*f/i,
  /\bdrop\s+(table|database)\b/i,
  /\btruncate\s+table\b/i,
  /\bmkfs\b/i,
  /\bdd\s+if=/i,
  /\bchmod\s+-R\s+777\b/i,
  /\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(sh|bash|zsh)\b/i,
  /\bsudo\b/i,
  /\bRemove-Item\b.*-Recurse/i,
  /\bformat\s+[a-z]:/i,
];

/** True for commands that delete, overwrite history or run as root: the card turns red. */
export function isDangerous(command: string): boolean {
  return DANGER.some((re) => re.test(command));
}

function detail(cwd: unknown, tool: string): string {
  const project = baseName(str(cwd));
  return project && tool ? `${project} • ${tool}` : project || tool;
}

/** A home folder as ~, so the path fits the screen. */
export function shortPath(path: string): string {
  return path.replace(/^(\/Users\/[^/]+|\/home\/[^/]+|[A-Za-z]:\\Users\\[^\\]+)(?=$|[\\/])/, "~");
}

/** Why the agent wants it: the reason fields the agents' tool calls carry. */
function reasonOf(input: Json): string {
  return str(input.description ?? input.justification ?? input.explanation ?? input.Explanation ?? input.reason);
}

/** The details behind a tap on the card: "Label: value" lines. */
export function infoLines(fields: [string, string][]): string {
  return fields
    .filter(([, v]) => v.trim())
    .map(([k, v]) => `${k}: ${v.replace(/\s*\n\s*/g, " ").trim()}`)
    .join("\n");
}

function toolInfo(input: Json, cwd: unknown, tool: string, extra: [string, string][] = []): string {
  return infoLines([["Why", reasonOf(input)], ...extra, ["Folder", shortPath(str(cwd))], ["Tool", tool]]);
}

function commandText(v: unknown): string {
  if (Array.isArray(v)) return v.map(str).join(" ");
  return str(v);
}

/** Title, body and flags for a tool call, shared by the three agents. */
function describeTool(
  name: string,
  input: Json,
): { title: string; body: string; code: boolean; danger: boolean; label: string } {
  const lower = name.toLowerCase();
  const command = commandText(input.command ?? input.cmd ?? input.CommandLine ?? input.commandLine);
  if (command && /bash|shell|exec|command|terminal|powershell/.test(lower)) {
    return { title: "Run this command?", body: command, code: true, danger: isDangerous(command), label: name };
  }
  const file = str(input.file_path ?? input.path ?? input.TargetFile ?? input.targetFile ?? input.AbsolutePath);
  if (file && /edit|write|replace|create|apply|patch|notebook/.test(lower)) {
    const verb = /write|create/.test(lower) ? "Write" : "Edit";
    const change = str(input.new_string ?? input.content ?? input.CodeContent ?? input.patch ?? "");
    return {
      title: `${verb} ${baseName(file)}?`,
      body: change ? `${file}\n\n${change}` : file,
      code: true,
      danger: false,
      label: name,
    };
  }
  if (/apply_patch/.test(lower) || typeof input.patch === "string") {
    return { title: "Apply this patch?", body: str(input.patch ?? input.input), code: true, danger: false, label: name };
  }
  const url = str(input.url ?? input.Url);
  if (url) return { title: `Open ${hostOf(url)}?`, body: url, code: false, danger: false, label: name };
  const mcp = /^mcp__(.+?)__(.+)$/.exec(name);
  if (mcp) {
    return {
      title: `Use ${mcp[2]} (${mcp[1]})?`,
      body: JSON.stringify(input, null, 1),
      code: true,
      danger: false,
      label: mcp[1]!,
    };
  }
  return { title: `Use ${name}?`, body: JSON.stringify(input, null, 1), code: true, danger: false, label: name };
}

function hostOf(url: string): string {
  try {
    return new URL(url).host || url;
  } catch {
    return url;
  }
}

function notifyPlan(source: AgentSource, title: string, cwd: unknown, body = "", timeoutS = 30): HookPlan {
  return {
    cards: [{ source, kind: "notify", title, detail: baseName(str(cwd)), body, timeoutS }],
    respond: () => null,
  };
}

const NO_PLAN: HookPlan = { cards: [], respond: () => null };

// ---------------------------------------------------------------- Claude Code

/** Claude Code's AskUserQuestion: one choice card per question, answered through updatedInput. */
function claudeQuestions(input: Json, cwd: unknown, timeoutS: number): HookPlan {
  const questions = Array.isArray(input.questions) ? input.questions.map(obj) : [];
  const usable = questions.filter((q) => Array.isArray(q.options) && q.options.length >= 2 && q.options.length <= 4);
  if (usable.length === 0 || usable.length !== questions.length) return NO_PLAN;
  const labels = usable.map((q) => (q.options as unknown[]).map((o) => str(obj(o).label ?? o)));
  return {
    cards: usable.map((q, i) => ({
      source: "claude",
      kind: "choice",
      title: str(q.header) || "Claude has a question",
      detail: detail(cwd, usable.length > 1 ? `question ${i + 1} of ${usable.length}` : "question"),
      body: [
        str(q.question),
        ...(q.options as unknown[]).map((o) => {
          const d = str(obj(o).description);
          return d ? `• ${str(obj(o).label)}: ${d}` : "";
        }),
      ]
        .filter(Boolean)
        .join("\n"),
      options: labels[i]!,
      timeoutS,
    })),
    respond(outcomes) {
      if (outcomes.length !== usable.length || outcomes.some((o) => !o.answered)) return null;
      const answers: Record<string, string> = {};
      usable.forEach((q, i) => {
        const o = outcomes[i]!;
        if (o.answered) answers[str(q.question)] = labels[i]![o.choice] ?? o.option;
      });
      return JSON.stringify({
        hookSpecificOutput: {
          hookEventName: "PermissionRequest",
          decision: { behavior: "allow", updatedInput: { ...input, answers } },
        },
      });
    },
  };
}

export function claudePlan(event: string, input: Json, options: BridgeOptions = {}): HookPlan {
  const timeoutS = options.timeoutS ?? 60;
  const cwd = input.cwd;
  switch (event) {
    case "PermissionRequest": {
      const tool = str(input.tool_name);
      const toolInput = obj(input.tool_input);
      if (tool === "AskUserQuestion") return claudeQuestions(toolInput, cwd, timeoutS);
      if (tool === "ExitPlanMode") {
        return approvePlan("claude", "PermissionRequest", {
          title: "Start on this plan?",
          detail: detail(cwd, "plan"),
          body: str(toolInput.plan),
          info: infoLines([["Folder", shortPath(str(cwd))], ["Mode", str(input.permission_mode)]]),
          code: false,
          danger: false,
          suggestions: [],
          timeoutS,
        });
      }
      const d = describeTool(tool, toolInput);
      const suggestions = Array.isArray(input.permission_suggestions) ? input.permission_suggestions : [];
      return approvePlan("claude", "PermissionRequest", {
        title: d.title,
        detail: detail(cwd, d.label),
        body: d.body,
        info: toolInfo(toolInput, cwd, tool, [["Mode", str(input.permission_mode)]]),
        code: d.code,
        danger: d.danger,
        suggestions,
        timeoutS,
      });
    }
    case "Notification": {
      const type = str(input.notification_type);
      // Permission prompts come through PermissionRequest as approval cards already.
      if (type === "permission_prompt") return NO_PLAN;
      const title =
        type === "idle_prompt" ? "Claude is waiting for you" : str(input.title) || str(input.message) || "Claude needs you";
      return notifyPlan("claude", title, cwd, title === str(input.message) ? "" : str(input.message));
    }
    case "Stop":
      return notifyPlan("claude", "Claude finished", cwd, str(input.last_assistant_message ?? ""));
    default:
      return NO_PLAN;
  }
}

/** An approval answered as Claude Code's and Codex's PermissionRequest decision. */
function approvePlan(
  source: "claude" | "codex",
  hookEventName: string,
  c: {
    title: string;
    detail: string;
    body: string;
    info: string;
    code: boolean;
    danger: boolean;
    suggestions: unknown[];
    timeoutS: number;
  },
): HookPlan {
  const always = c.suggestions.length > 0;
  const options = always ? ["Allow", "Always allow", "Deny"] : ["Allow", "Deny"];
  return {
    cards: [
      {
        source,
        kind: "approve",
        title: c.title,
        detail: c.detail,
        body: c.body,
        info: c.info,
        code: c.code,
        danger: c.danger,
        options,
        // A risky command starts on Deny, so a quick press of OK doesn't run it.
        selected: c.danger ? options.length - 1 : 0,
        timeoutS: c.timeoutS,
      },
    ],
    respond([o]) {
      if (!o?.answered) return null;
      const label = options[o.choice];
      const decision: Json =
        label === "Deny"
          ? { behavior: "deny", message: "Denied on the keyboard." }
          : label === "Always allow"
            ? { behavior: "allow", updatedPermissions: c.suggestions }
            : { behavior: "allow" };
      return JSON.stringify({ hookSpecificOutput: { hookEventName, decision } });
    },
  };
}

// ---------------------------------------------------------------------- Codex

export function codexPlan(event: string, input: Json, options: BridgeOptions = {}): HookPlan {
  const timeoutS = options.timeoutS ?? 60;
  const cwd = input.cwd;
  switch (event) {
    case "PermissionRequest": {
      const toolInput = obj(input.tool_input ?? input.input);
      const d = describeTool(str(input.tool_name) || "shell", toolInput);
      return approvePlan("codex", "PermissionRequest", {
        title: d.title,
        detail: detail(cwd, d.label),
        body: d.body,
        info: toolInfo(toolInput, cwd, str(input.tool_name) || "shell"),
        code: d.code,
        danger: d.danger,
        // Codex hooks can't add rules: no Always allow.
        suggestions: [],
        timeoutS,
      });
    }
    case "Stop":
      return notifyPlan("codex", "Codex finished", cwd, str(input.last_assistant_message ?? ""));
    default:
      return NO_PLAN;
  }
}

// ---------------------------------------------------------------- Antigravity

export function antigravityPlan(event: string, input: Json, options: BridgeOptions = {}): HookPlan {
  const timeoutS = options.timeoutS ?? 25;
  const cwd = input.cwd ?? (Array.isArray(input.workspacePaths) ? input.workspacePaths[0] : "");
  switch (event) {
    case "PreToolUse": {
      const call = obj(input.toolCall);
      const d = describeTool(str(call.name), obj(call.args));
      const info = toolInfo(obj(call.args), cwd, str(call.name));
      const opts = ["Allow", "Deny"];
      return {
        cards: [
          {
            source: "antigravity",
            kind: "approve",
            title: d.title,
            detail: detail(cwd, d.label),
            body: d.body,
            info,
            code: d.code,
            danger: d.danger,
            options: opts,
            selected: d.danger ? 1 : 0,
            timeoutS,
          },
        ],
        respond([o]) {
          // No answer: Antigravity asks in its own window.
          if (!o?.answered) return JSON.stringify({ decision: "ask", reason: "No answer on the keyboard." });
          return JSON.stringify(
            o.choice === 0
              ? { decision: "allow", reason: "Allowed on the keyboard." }
              : { decision: "deny", reason: "Denied on the keyboard." },
          );
        },
      };
    }
    case "Stop":
      return notifyPlan("antigravity", "Antigravity finished", cwd);
    default:
      return NO_PLAN;
  }
}

/** The plan for a hook call. event defaults to the input's hook_event_name (or hookEventName). */
export function hookPlan(tool: AgentTool, input: unknown, event?: string, options: BridgeOptions = {}): HookPlan {
  const json = obj(input);
  const name = event || str(json.hook_event_name ?? json.hookEventName ?? (tool === "antigravity" ? "PreToolUse" : ""));
  switch (tool) {
    case "claude":
      return claudePlan(name, json, options);
    case "codex":
      return codexPlan(name, json, options);
    case "antigravity":
      return antigravityPlan(name, json, options);
  }
}

/** The hook settings that send each tool's prompts to the keyboard, for the setup docs and the app. */
export function hookSetup(tool: AgentTool, command = "doghouse-agent"): { file: string; json: string } {
  const run = (event: string) => `${command} ${tool} ${event}`;
  switch (tool) {
    case "claude":
      return {
        file: "~/.claude/settings.json",
        json: JSON.stringify(
          {
            hooks: {
              PermissionRequest: [{ matcher: "*", hooks: [{ type: "command", command: run("PermissionRequest"), timeout: 120 }] }],
              Notification: [{ hooks: [{ type: "command", command: run("Notification"), timeout: 10 }] }],
              Stop: [{ hooks: [{ type: "command", command: run("Stop"), timeout: 10 }] }],
            },
          },
          null,
          2,
        ),
      };
    case "codex":
      return {
        file: "~/.codex/hooks.json",
        json: JSON.stringify(
          {
            hooks: {
              PermissionRequest: [{ hooks: [{ type: "command", command: run("PermissionRequest"), timeout: 120 }] }],
              Stop: [{ hooks: [{ type: "command", command: run("Stop"), timeout: 10 }] }],
            },
          },
          null,
          2,
        ),
      };
    case "antigravity":
      return {
        file: "~/.gemini/config/hooks.json",
        json: JSON.stringify(
          {
            "doghouse-keyboard": {
              PreToolUse: [
                { matcher: "run_command", hooks: [{ type: "command", command: run("PreToolUse"), timeout: 60 }] },
              ],
              Stop: [{ type: "command", command: run("Stop"), timeout: 10 }],
            },
          },
          null,
          2,
        ),
      };
  }
}
