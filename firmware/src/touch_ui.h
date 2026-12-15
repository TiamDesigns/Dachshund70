/*
 * The colour touch screen UI (kb/ui.h) on a Zephyr display: board status,
 * lights, settings and AI agent cards. Built instead of the text status
 * screen when the panel overlay is a colour one (CONFIG_KB_TOUCH_UI, for
 * example displays/waveshare-2in8-touch-lcd.overlay). It implements the
 * status_screen_* calls too, so the rest of the firmware drives either
 * screen the same way.
 *
 * Without CONFIG_KB_TOUCH_UI every call here is a no-op.
 */
#ifndef TOUCH_UI_H
#define TOUCH_UI_H

#include <stdbool.h>
#include <stdint.h>

#include "kb/agent.h"

#if defined(CONFIG_KB_TOUCH_UI)

/* The agent cards, guarded by keyboard_lock() (the config protocol's lock). */
struct kb_agent *touch_ui_agent(void);
/* A card was shown or cancelled (from the config protocol, with the lock held). */
void touch_ui_agent_changed(void);

/* True while knob turns belong to the screen (a card is up, or the user gave it the knob). */
bool touch_ui_wants_knob(void);
/* From the scan thread: a knob detent, and the UI_* keys (enum kb_ui_key). Never block. */
void touch_ui_knob(int8_t steps);
void touch_ui_key(uint8_t key);
/* From the scan thread: n new key presses, for the words-per-minute tile. */
void touch_ui_count_presses(uint8_t n);

#else

static inline struct kb_agent *touch_ui_agent(void)
{
    return 0;
}

static inline void touch_ui_agent_changed(void)
{
}

static inline bool touch_ui_wants_knob(void)
{
    return false;
}

static inline void touch_ui_knob(int8_t steps)
{
    (void)steps;
}

static inline void touch_ui_key(uint8_t key)
{
    (void)key;
}

static inline void touch_ui_count_presses(uint8_t n)
{
    (void)n;
}

#endif /* CONFIG_KB_TOUCH_UI */

#endif /* TOUCH_UI_H */
