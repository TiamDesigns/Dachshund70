# AI agent cards on the keyboard's screen

With the colour touch screen (`firmware/displays/waveshare-2in8-touch-lcd.overlay`),
coding agents can ask on the keyboard: approve or deny a command, pick an
answer to a question, or just say they're done. Cards come from the
`doghouse-agent` bridge, which runs as a hook of each agent.

## How it works

1. The agent runs its hook with the event as JSON on stdin.
2. `doghouse-agent` (host-lib, `src/bin/doghouse-agent.ts`) turns it into one
   or more cards (`src/agent-bridge.ts`), finds the keyboard over HID and
   uploads them (`agent_begin`, `agent_text`, `agent_show`).
3. The screen slides the card up. Tap an option, or turn the knob and press a
   key mapped to `UI_OK` (`UI_BACK` denies or sends it back).
4. The bridge polls (`agent_poll`) until the card is answered, sent back or
   expired, and prints the agent's decision.
5. With no answer, no keyboard, or AI cards switched off, it prints nothing
   (Antigravity: `ask`), so the agent asks on the computer as usual.

| Agent | Hook | On the screen | Answer |
|---|---|---|---|
| Claude Code | `PermissionRequest` | Allow, Always allow (when Claude offers a rule), Deny; AskUserQuestion as choice cards | `decision.behavior`, `updatedPermissions`, `updatedInput.answers` |
| Claude Code | `Notification`, `Stop` | Toast and Inbox entry | none |
| Codex | `PermissionRequest` | Allow, Deny | `decision.behavior` |
| Codex | `Stop` | Toast | none |
| Antigravity | `PreToolUse` (`run_command`) | Allow, Deny | `decision`: allow, deny, or ask when unanswered |
| Antigravity | `Stop` | Toast | none |

Commands that delete, rewrite history or run as root (`rm -rf`, `git push
--force`, `git reset --hard`, `sudo`, piping curl into a shell, ...) get a red
card that starts on Deny.

## Set up

```
cd host-lib && npm ci && npm install --no-save node-hid && npm run build && npm link
doghouse-agent setup claude        # or codex, antigravity: prints the hook settings
doghouse-agent test approve        # shows a sample card on the keyboard
```

Doghouse's AI tools tab shows the same settings with a Copy button. Codex
asks you to trust new hooks once (`/hooks`). `DOGHOUSE_AGENT_TIMEOUT` sets how
long a card waits (60 s; Antigravity 25 s, inside its hook timeout).
`DOGHOUSE_AGENT_DEBUG=1` logs to stderr.

## Limits

- A question with more than four options, or one wanting typed text, stays on
  the computer. Multi-select questions take one pick from the screen.
- Codex and Antigravity hooks can't save an "always allow" rule, so their cards
  have Allow and Deny only.
- Each hook call opens the keyboard for itself. The Doghouse app can stay open
  at the same time.
- Hook formats checked in December 2026 against
  https://code.claude.com/docs/en/hooks, https://developers.openai.com/codex/hooks
  and https://antigravity.google/docs/hooks.
