# firmware/displays/

One devicetree overlay per supported panel on the Dachshund70's display
signals. Pick one at build time:

```
west build -p -b dachshund70/nrf52840 -d build/firmware firmware -- -DBOARD_ROOT="$PWD" -DEXTRA_DTC_OVERLAY_FILE=displays/oled-ssd1306-128x64.overlay
```

With no overlay, the firmware is built without a screen. CI builds a UF2 for
every panel below.

| Overlay | Panel | Bus | Text grid (10×16 font) |
|---|---|---|---|
| `oled-ssd1306-128x32` | 0.91" SSD1306, 128×32 | I2C 0x3C | 12 × 2 |
| `oled-ssd1306-128x64` | 0.96" SSD1306, 128×64 | I2C 0x3C | 12 × 4 |
| `oled-sh1106-128x64` | 1.3" SH1106, 128×64 | I2C 0x3C | 12 × 4 |
| `oled-sh1107-128x128` | 1.12" SH1107, 128×128 | I2C 0x3C | 12 × 8 |
| `eink-2in13-v4` | Waveshare 2.13" e-Paper V4 (GDEY0213B74, SSD1680), 250×122 | SPI | 25 × 7 |
| `eink-2in13-v4-portrait` | The same panel on end, 120×248 | SPI | 12 × 15 |
| `sharp-ls027b7dh01-portrait` | 2.7" Sharp memory LCD LS027B7DH01, 400×240, on end: 240×400 | SPI | 24 × 25 |
| `waveshare-2in8-touch-lcd` | Waveshare 2.8" Capacitive Touch LCD (ST7789T3, CST328), 240×320 colour IPS: the case's screen | SPI | colour UI, see below |

## Colour touch UI

With `waveshare-2in8-touch-lcd` the firmware runs the Doghouse colour UI
(`firmware/core/include/kb/ui.h`, drawn by `firmware/src/touch_ui.c`) instead
of the text grid below. It has four tabs: Home (layer, words per minute,
lights, locks and the connection), Lights (effect, brightness, speed, colour),
Settings (debounce, tapping term, N-key rollover, sleep, screen brightness,
theme, AI cards) and Inbox (recent AI notifications). Cream and Den
(dark) themes.

AI agent cards come from the PC over the config protocol (`agent_begin`,
`agent_text`, `agent_show`, `agent_poll`, `agent_cancel`). The Doghouse
bridge (`host-lib`, `doghouse-agent`) sends them from Claude Code, Codex and
Antigravity hooks. A card can be a notification, an approval (Deny / Allow,
plus Always allow) or a choice between up to four options. Answer it by
touch, or turn the knob and press a key mapped to `UI_OK` (`UI_BACK` denies).
While a card is up the knob moves the selection instead of sending its
keycodes. A card that isn't answered in time goes back to the PC's own
prompt.

The UI is drawn in bands of 240×`CONFIG_KB_TOUCH_UI_BAND_ROWS` RGB565 pixels,
so it needs no frame buffer. On the Dachshund70 (nRF52840) J4 has no I2C, so
the overlay wires the LCD only (backlight on J4-8) and the UI works with the
knob and keys. The CST328 touch controller is polled over I2C when the
overlay gives the `dachshund,touch-ui` node a `touch` phandle (the wired
RP2350B board, once it has a Zephyr port). The simulator in
`firmware/core/sim/` renders the same UI on a PC.

The portrait overlays choose a `dachshund,display-rotate` node
(`firmware/src/display_rotate.c`) as the display. It reports the panel's size
turned by 90°, and turns each frame back before writing it to the panel, so
the character framebuffer draws in portrait. It handles both 1-bit layouts:
bytes down the columns (SSD16xx) and bytes along the rows (Sharp). The SSD16xx
driver's own `rotation` property doesn't do this: it keeps reporting the
landscape size. The Sharp driver (`sharp,ls0xx`) has no rotation at all.

## Wiring

From mainboard rev 1.3 the Sharp LS027B7DH01 is on its own screen board
(`hardware/Dachshund70-Screen/`, rev 3.0) with its 5 V boost and the layer and
battery LEDs. A 12-way 0.5 mm FFC joins it to the mainboard's J4: 1-2 LED_VDD,
3 GND, 4 LED data, 5 GND, 6 CLK, 7 DIN, 8 CS, 9 DC, 10 RST, 11 BUSY, 12 3V3
(the screen board README has the full table). Without a screen board (the
Lite) the firmware is built with no display overlay.

`&display_header` keeps the numbering of the old 8-pin e-paper header (3 DIN,
4 CLK, 5 CS, 6 DC, 7 RST, 8 BUSY), so the MCU pins and every overlay are
unchanged. The Sharp uses them as SI, SCLK, SCS (active high), EXTCOMIN, DISP
and the boost enable (pulled high on the board). The OLED and e-paper overlays
still build, but they no longer plug into the mainboard: they need a wired
adapter to the same MCU pins. Pins come from `boards/Dachshund70/board.json`. Overlays refer to J4
pins only through `<&display_header PIN FLAGS>`; the host-lib tests reject
raw `&gpio` references here.

## What is shown

The screen draws the layout from `firmware/core/include/kb/screen.h`, a grid
of character cells. By default:

- Row 0: active layer (left) and battery (right)
- Row 1: lock keys (left) and connection (right)
- Row 2: custom text, centred, if the panel has the row

Kconfig options under "Dachshund70 keyboard → Status screen" change it
without code changes: `CONFIG_KB_SCREEN_TEXT`, the `CONFIG_KB_SCREEN_SHOW_*`
switches, `CONFIG_KB_SCREEN_FONT_INDEX`, `CONFIG_KB_SCREEN_INVERT` and
`CONFIG_KB_SCREEN_EPD_MIN_INTERVAL_MS`. Put the settings in a `.conf` file in
`firmware/`, for example `CONFIG_KB_SCREEN_TEXT="Hello"`, and add
`-DEXTRA_CONF_FILE=<that file>` after the `--` (separate several files with
`;`, e.g. together with `release.conf`).

At run time, `status_screen_set_layout()` replaces the whole layout (widget
positions, alignment, text and layer names), after validating it. Once the
config protocol exists (phase 5), the configurator will use it to edit the
screen.

Layer and battery currently show "Base" and "BAT --": the keymap arrives in
phase 3 and battery measurement in phase 13. Lock state and the USB
connection are live now.

## Adding a panel

Copy the panel's node from Zephyr's `boards/shields/` (ssd1306,
waveshare_epaper and others). Put it under `&display_i2c` or under a
`zephyr,mipi-dbi-spi` node using `&display_spi`, as the files here do. Then
replace the Arduino header references with `&display_header` pin numbers,
and add the overlay to the CI matrix.
