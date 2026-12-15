# Doghouse screen: design notes

The screen is a Waveshare 2.8" IPS panel, 240 × 320 (about 143 ppi, so 1 mm ≈ 5.6 px), seen from 50–60 cm while typing. Everything on it should read at a glance and be easy to hit with a thumb. `src/ui.c` follows these numbers. The mockups and demo videos are made with `ui_sim` (see `README.md`).

## Grid

- A 4 px grid. Side margins are 12 px, so content is 216 px wide. Gutters are 8 px.
- The status strip runs y 0–24, page titles sit at y 26, content runs y 60–268, and the tab bar runs y 268–320 (52 px).
- Agent cards fill the whole screen, with no strip and no tab bar.

## Type

Fredoka for the UI and JetBrains Mono for code, both SIL OFL. They are packed by `tools/gen_ui_assets.py`.

| Style | Size / weight | Use |
|---|---|---|
| caption | 14 / 500 | metadata, hints, tab labels, section headers (letter-spaced, caps) |
| body | 17 / 500 | values, option text |
| label | 17 / 600 | row labels, buttons, agent names |
| title | 24 / 600 | page and card titles, result words |
| display | 40 / 600 | words per minute, splash wordmark |
| mono | 13 / 500 | commands and diffs, 17 px lines |

Nothing on screen is smaller than 14 px. The v01 UI used 13 px.

## Colour

There are two themes: Cream (light) and Den (dark). Every text colour is at least 4.5:1 on the surface it sits on.

- **Cream**
  - Text `3A2A1F` (11.5:1 on bg).
  - Muted text `6B5544` (5.9:1).
  - Faint text `735D4B` (5.2:1; it was `86705C`, 3.9:1).
  - Accent `A84A26`, with `FFFAF3` on it (5.5:1).
- **Den**
  - Text `F2E6D6`.
  - Muted text `C0AA94`.
  - Faint text `A38D7A`.
  - Fills (accent, sage, danger) carry dark `1C1511` text, which fixes the v01 Allow button's 2.3:1.
- **Terminal box**, the same in both themes:
  - Background `221914`, ink `F2E6D6`.
  - `+` lines `9CCB7A` and `-` lines `F08A78`, each with a 2 px bar in the gutter so they don't rely on colour alone.
  - The `$` prompt is `D9774B`.

## Components

- **Touch targets** are at least 44 px. Card buttons are 52 px tall, list rows 44 px, swatches 36 × 36 hit areas, and slider pills 34 px with a 40 px hit zone.
- **Focus ring (knob)**
  - A 2 px accent ring, offset 4 px, that slides between targets in 140 ms.
  - On pages it appears only after the knob or OK is used, and hides after 8 s.
  - On cards it is always shown.
  - While a row is being edited, it gets a pulsing glow.
- **Settings**
  - Three sections: Typing, Display & power, AI tools.
  - Toggles are 44 × 26.
  - Theme is a segmented control.
  - Numeric rows open a stepper underneath (− value +, 56 × 42 buttons), which slides open in 180 ms.
  - The list scrolls by drag or by knob, easing to its target. It has a scroll bar and fades top and bottom.
- **Inbox:** 52 px rows. Each outcome is an icon in its own colour (check, cross, clock, terminal, bell, or a pulsing dot while waiting).

## Agent cards

- **Header**
  - A 4 px countdown bar across the top. It is the agent's colour, turns ochre at 10 s, and turns red at 5 s.
  - The agent's own dachshund avatar (40 px; 30 px in the Inbox and toasts), its name and the context. Claude Code is a ginger dog with a cream bandana, Codex is a black-and-tan with glasses, Antigravity is a golden dog with goggles, and any other agent is a plain brown dog. The agents keep their real names.
  - Seconds left, which pulse in the last 5 s.
- **Layout:** the question in title type (two lines at most), then the body. Short bodies are balanced in the space above the buttons.
- **Details** (tap the card)
  - A tap anywhere on the question or body opens the details in place (240 ms crossfade). The header's badge and name give way to a Back pill; the answer track stays, so you can answer from the details.
  - The details show the full title, the full body, then the agent's extra lines ("Why", "Folder", "Tool", "Mode"; protocol field 7, sent when the board has `agent_details`), then where it came from and when it was asked. The list scrolls by drag or knob, with a scroll bar.
  - A "More ›" pill marks cards that have details or a cut-off body, and the hint line says "Tap for details".
  - Back, the BACK key or a second tap on Back closes them.
- **Later** (swipe up)
  - Drag the card up: the page shows underneath behind a scrim, with a pill that reads "Later: back to the Inbox" and turns to the accent, "Let go: back to the Inbox", past 70 px.
  - Letting go past 70 px sends the card up and away (260 ms) and puts it back in the Inbox, still waiting. Its countdown keeps running; the computer still sees it as waiting. Short of 70 px, the card springs back.
  - A waiting row in the Inbox reads "Tap to answer". Tapping it brings the card back.
- **Swipe to answer** (approvals with Deny and Allow)
  - A 56 px track across the bottom: Deny with a cross on the left, Allow with a check on the right, and a paw in the middle.
  - Drag the paw right to allow or left to deny. Letting go past 70 % of the travel answers; short of that the paw springs back (320 ms, back-out). The drag can start anywhere on the track.
  - As the paw moves, the track and paw take the colour of that side, the question leans a quarter of the way with it, the card takes a wash of the colour, and an ALLOW or DENY stamp fades in. The paw turns into a check or a cross near the end.
  - A tap on the track answers nothing: the paw wiggles to show it slides.
  - Extra options, such as Always allow, are full-width buttons above the track. Questions (choice cards) keep tap-to-answer rows.
  - The knob visits options in reading order. On Deny or Allow the paw leans 40 % towards that side and its label turns bold; UI_OK answers.
- **Risky requests** (`danger` flag)
  - A red top edge and a "Risky" banner, while the title stays in normal text colour.
  - The right end reads "Hold" in red. Swipe right and keep the paw at the end for 800 ms: a red line fills along the track, and the hint says "Keep holding...". Letting go early springs back. Swiping left denies as usual.
  - Focus starts on Deny. By keys, Allow needs OK twice within 3 s.
  - The hint line says "Swipe right and hold to allow".
- **Confirming:** touch first. The PEC09 encoder has no push switch, so the knob's pick is confirmed by the UI_OK key.
- **Results:** a soft tint of the result colour, a ripple, and the agent's own dachshund on a soft disc with a small check, cross or clock badge. The dog keeps its colours; what it does tells you the result. Allowed: it hops twice and sparks fly. Denied: it shakes its head, turns its back and huffs. Sent: it trots in with a letter in its mouth. Timed out: it lies down and sleeps, breathing, with drifting z's. ("On your computer" keeps the terminal disc.) The dog art is paletted (`kb_gfx_image_pal`): one drawing per mood, recoloured per agent, with an accessories layer so each dog wears only its own bandana, glasses or goggles. Then the result word and one line of consequence ("Claude Code will go ahead"). The result holds for 1.25 s, then the card slides away (ease-in, 200 ms).
- **Notifications** are a toast that drops in and shows how long it will stay. While a card is up, a notification goes to the Inbox only.

## Motion

| Element | Duration | Easing |
|---|---|---|
| Page slide, tab pill (stretches mid-way) | 240 ms | ease-out cubic |
| Card in from the bottom | 300 ms | ease-out |
| Card contents, staggered 45 ms each | 220 ms each | ease-out, 14 px rise and fade |
| Card or result out | 200 ms | ease-in |
| Focus ring / highlight slide | 140 ms | ease-out |
| Stepper opening | 180 ms | ease-out |
| Press | 100 ms | 2 px drop and 8 % darker |
| Result disc pop, dog hop-in | 340 / 300 ms | back-out |
| Result ripple | 560 ms | ease-out, fading |
| Swipe spring-back | 320 ms | back-out |
| Details open / close | 240 ms | ease-out crossfade |
| Swipe up to the Inbox (fly away) | 260 ms | ease-in |
| Result dog: hops / head shake, turn at 420 ms / trot in | ~600 / 420 ms / 360 ms | sine / ease-out |
| Tap nudge (paw wiggle) | 700 ms | two swings, dying away |
| Paw to the end on answer | 160 ms | ease-out |
| Swipe and hold to allow (risky) | 800 ms | linear fill |
| Toast in / out | 260 / 200 ms | ease-out / ease-in |
| List scroll easing | ~90 ms constant | exponential |

## Brand details

- On Home, a dachshund runs inside the words-per-minute card while you type, its legs keeping pace, with speed lines behind it (more lines the faster you type). It sits when you pause and naps (with a "z") 5 s after you stop.
- On Settings, a dachshund peeks in over the edge of the list.
- The splash's "BOARDS" letters settle together under the wordmark while the dog trots across.
- The empty Inbox shows a sleeping pup and "Nothing to sniff out".
- After Allowed, the dog gives a small wag.

The screen idles without redraws, except while the dog runs, a card or toast is up, or the lights preview runs.
