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
  - A 40 px agent badge, the agent's name and the context.
  - Seconds left, which pulse in the last 5 s.
- **Layout:** the question in title type (two lines at most), then the body. Short bodies are balanced in the space above the buttons.
- **Buttons**
  - Deny | Allow sit on the same bottom row on every approval.
  - Extra options, such as Always allow, are full-width rows above them.
  - The knob visits options in reading order.
- **Risky requests** (`danger` flag)
  - A red top edge and a "Risky" banner, while the title stays in normal text colour.
  - Focus starts on Deny.
  - Allow needs an 800 ms hold by touch. A quick tap does nothing and focus goes back to Deny.
  - By keys, Allow needs OK twice within 3 s.
- **Confirming**
  - The PEC09 encoder has no push switch, so confirming is the UI_OK key or a tap.
  - The hint line says so ("Turn the knob, then press OK").
- **Results:** a soft tint of the result colour, a ripple, a disc that pops (back-out), the result word, and one line of consequence ("Claude Code will go ahead"). The result holds for 1.25 s, then the card slides away (ease-in, 200 ms).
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
| Result disc pop | 340 ms | back-out |
| Result ripple | 560 ms | ease-out, fading |
| Hold to allow | 800 ms | linear fill |
| Toast in / out | 260 / 200 ms | ease-out / ease-in |
| List scroll easing | ~90 ms constant | exponential |

## Brand details

- On Home, a dachshund trots along a rug at the bottom of the screen, at the pace you type. It naps (with a "z") 5 s after you stop.
- The splash's "BOARDS" letters settle together under the wordmark while the dog trots across.
- The empty Inbox shows a sleeping pup and "Nothing to sniff out".
- After Allowed, the check gives a small wag.
- Home's words-per-minute card shows the last minute as a line.

The screen idles without redraws, except while the dog trots, a card or toast is up, or the lights preview runs.
