/*
 * The touch screen UI (240 x 320 portrait colour panel), themed as
 * Doghouse Boards: board status, lights, settings, and an inbox for AI
 * agent cards, with approvals and questions answered by touch, or by the
 * knob and the UI_* keys.
 *
 * Hardware-independent: the firmware feeds in touch points, knob steps, key
 * presses and the time, and draws the frames kb_ui_draw() renders into
 * bands of RGB565 (kb/gfx.h). The host tests and the screen simulator run
 * the same code.
 *
 * Threading: kb_ui_draw() reads only the UI's own copy of the state, so the
 * firmware can draw without its lock. Everything else may touch the agent
 * cards and must be called with the lock that guards them.
 */
#ifndef KB_UI_H_INCLUDED
#define KB_UI_H_INCLUDED

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "kb/agent.h"
#include "kb/gfx.h"

#define KB_UI_W 240
#define KB_UI_H 320

enum kb_ui_page {
    KB_UI_HOME = 0,
    KB_UI_LIGHTS,
    KB_UI_SETTINGS,
    KB_UI_INBOX,
    KB_UI_PAGE_COUNT
};

/* kb_ui_key(): the UI_OK, UI_BACK, UI_NEXT and UI_PREV keycodes. */
enum kb_ui_key {
    KB_UI_KEY_OK = 0,
    KB_UI_KEY_BACK,
    KB_UI_KEY_NEXT,
    KB_UI_KEY_PREV,
};

enum kb_ui_theme {
    KB_UI_THEME_CREAM = 0,
    KB_UI_THEME_DEN = 1,
};

#define KB_UI_EFFECT_COUNT      6 /* Solid, Breathe, Ember, Rainbow, Ripple, Off */
#define KB_UI_HUE_COUNT         6
#define KB_UI_DOG_COAT_COUNT    6 /* Chestnut, Black & Tan, Chocolate, Cream, Red, Silver */
#define KB_UI_DOG_PATTERN_COUNT 5 /* Solid, Tan Points, Dapple, Piebald, Tuxedo */
#define KB_UI_DOG_NECK_COUNT    4 /* None, Collar, Bandana, Bowtie */
#define KB_UI_DOG_HEAD_COUNT    4 /* None, Glasses, Goggles, Crown */

/* Settings rows */
enum kb_ui_setting {
    KB_UI_SET_DEBOUNCE = 0,
    KB_UI_SET_TAPPING,
    KB_UI_SET_NKRO,
    KB_UI_SET_SLEEP,
    KB_UI_SET_SCREEN,
    KB_UI_SET_THEME,
    KB_UI_SET_AGENT,
    KB_UI_SET_DOG,
    KB_UI_SET_COUNT
};

/* What the board reports; the firmware writes these and calls kb_ui_invalidate(). */
struct kb_ui_status {
    char board[16];
    char owner[16];
    char layer[10];
    uint8_t layer_index;
    uint8_t locks;     /* KB_LOCK_* (kb/screen.h) */
    uint8_t transport; /* enum kb_transport (kb/screen.h) */
    int8_t battery_pct; /* negative: no battery */
    bool charging;
    uint16_t wpm;
    uint16_t poll_hz;
};

/* What the screen can change. */
struct kb_ui_settings {
    uint8_t debounce_ms;      /* 1-30 */
    uint16_t tapping_term_ms; /* 100-500 */
    bool nkro;
    uint8_t sleep_min;        /* 0 (never), 5, 10, 15, 30, 60 */
    uint8_t screen_pct;       /* backlight, 10-100 */
    uint8_t theme;            /* enum kb_ui_theme */
    bool agent_cards;         /* AI cards on or off */
    uint8_t effect;           /* lights, 0 to KB_UI_EFFECT_COUNT - 1 */
    uint8_t brightness;       /* lights, 0-100 */
    uint8_t speed;            /* lights, 0-100 */
    uint8_t hue;              /* lights, 0 to KB_UI_HUE_COUNT - 1 */
    uint8_t dog_coat;         /* 0 to KB_UI_DOG_COAT_COUNT - 1 */
    uint8_t dog_pattern;      /* 0 to KB_UI_DOG_PATTERN_COUNT - 1 */
    uint8_t dog_neck;         /* 0 to KB_UI_DOG_NECK_COUNT - 1 */
    uint8_t dog_head;         /* 0 to KB_UI_DOG_HEAD_COUNT - 1 */
    uint8_t dog_accent;       /* 0 to KB_UI_HUE_COUNT - 1 */
};

/* kb_ui_take_changes() bits */
#define KB_UI_CHANGED_SETTINGS 0x01u /* debounce, tapping term, NKRO, sleep */
#define KB_UI_CHANGED_LIGHTS   0x02u
#define KB_UI_CHANGED_SCREEN   0x04u /* backlight or theme */
#define KB_UI_CHANGED_AGENT    0x08u /* AI cards switched on or off */
#define KB_UI_CHANGED_DOG      0x10u /* mascot colour, pattern or accessories */

#define KB_UI_HISTORY 6

struct kb_ui_history {
    bool used;
    uint8_t source;
    uint8_t kind;
    uint8_t outcome; /* 0 info, 1 allowed / picked, 2 denied, 3 back to the computer, 4 timed out */
    uint32_t at_ms;
    uint16_t id;
    char title[40];
    char answer[KB_AGENT_OPTION_MAX];
};

struct kb_ui_anim {
    uint32_t start;
    uint16_t dur;
};

struct kb_ui {
    struct kb_agent *agent;
    struct kb_ui_status status;
    struct kb_ui_settings set;
    uint8_t prev_effect; /* remembered non-Off effect for Lights power toggle */
    uint32_t changes;
    uint32_t now;
    bool dirty;

    uint8_t page;
    uint8_t prev_page;
    struct kb_ui_anim page_anim;
    int8_t page_dir;
    uint8_t focus[KB_UI_PAGE_COUNT]; /* the knob's row on each page */
    uint8_t focus_prev;              /* the row the focus highlight slides from */
    struct kb_ui_anim focus_anim;
    int16_t scroll[KB_UI_PAGE_COUNT];    /* list pages scroll, in pixels */
    int16_t scroll_to[KB_UI_PAGE_COUNT]; /* where the scroll is easing to */
    bool editing;                    /* the knob changes the focused row's value */
    struct kb_ui_anim edit_anim;     /* the edited row opening */
    uint32_t knob_until;             /* the knob drives the UI until then */
    struct kb_ui_anim splash;

    /* The approval or question on screen (a copy, for drawing). */
    bool card_open;
    struct kb_agent_card card;
    uint32_t agent_gen;
    struct kb_ui_anim card_anim; /* sliding in */
    uint8_t card_sel;
    uint8_t card_sel_prev;      /* the focus ring slides from here */
    bool card_knob;             /* the knob or keys were used on this card: show their pick */
    struct kb_ui_anim sel_anim;
    int16_t card_scroll; /* body lines scrolled */
    /* Risky cards: allow by holding (touch) or pressing twice (knob). */
    bool holding;
    struct kb_ui_anim hold_anim;
    uint32_t armed_until;
    /* Approvals: the paw on the swipe track (right allows, left denies). */
    int16_t swipe_dx;              /* thumb offset from the middle, px */
    int16_t swipe_start;           /* thumb offset when the drag began */
    int16_t swipe_from;            /* where the thumb eases from */
    bool swiping;                  /* a finger drags the thumb */
    bool swipe_done;               /* answered: the thumb eases to its end */
    struct kb_ui_anim swipe_anim;  /* spring back, or to the end */
    struct kb_ui_anim nudge_anim;  /* a tap on the track: show that it slides */
    /* A tap on the card shows its details; swiping it up puts it off for later. */
    bool details;
    struct kb_ui_anim details_anim; /* sliding in or out */
    int16_t details_scroll;         /* px */
    int16_t details_scroll0;        /* the scroll when the finger went down */
    bool lifting;                   /* a finger drags the card up */
    int16_t lift_dy;                /* how far up, px (0 or less) */
    int16_t lift_from;              /* where it springs back or flies off from */
    struct kb_ui_anim lift_anim;
    bool ignoring;                  /* flying off the top, to the Inbox */
    uint16_t reopen_id;             /* open this card next (tapped in the Inbox) */
    bool reopen;
    uint8_t result;      /* 0 none, else the history outcome being stamped */
    uint8_t result_choice;
    struct kb_ui_anim result_anim;
    bool closing;
    struct kb_ui_anim close_anim;

    /* Notification toast */
    bool toast_open;
    struct kb_agent_card toast;
    struct kb_ui_anim toast_anim;
    uint16_t seen_notify[8];
    uint8_t seen_next;

    struct kb_ui_history history[KB_UI_HISTORY];
    uint8_t unread;

    /* Touch tracking */
    bool touching;
    int16_t touch_x, touch_y, touch_x0, touch_y0;
    uint32_t touch_t0;
    int16_t press_target; /* hit target under the finger, -1 none */
    struct kb_ui_anim press_anim;

    int16_t touch_scroll0; /* the list's scroll when the finger went down */
    bool scrolling;        /* this touch scrolls a list */

    /* Home & Mascot customizer */
    bool dog_open;
    uint8_t dog_row;
    uint8_t dog_row_prev;
    struct kb_ui_anim dog_anim;
    uint32_t last_tick;
    uint32_t dog_pos;     /* 1/1024 px */
    uint32_t dog_idle_at; /* when typing stopped */
};

void kb_ui_init(struct kb_ui *ui, struct kb_agent *agent, uint32_t now_ms);
/* Show the boot splash for ms milliseconds. */
void kb_ui_splash(struct kb_ui *ui, uint16_t ms, uint32_t now_ms);
/* Pick up agent cards and advance animations. Returns true if a redraw is due. */
bool kb_ui_tick(struct kb_ui *ui, uint32_t now_ms);
/* Draw the current frame into one band. */
void kb_ui_draw(const struct kb_ui *ui, struct kb_gfx *g);

/* Input. A touch is reported while held (down) and once when it lifts. */
void kb_ui_touch(struct kb_ui *ui, bool down, int16_t x, int16_t y, uint32_t now_ms);
void kb_ui_knob(struct kb_ui *ui, int8_t steps, uint32_t now_ms);
void kb_ui_key(struct kb_ui *ui, uint8_t key, uint32_t now_ms);
/* True while knob turns should go to the UI instead of the keymap. */
bool kb_ui_wants_knob(const struct kb_ui *ui, uint32_t now_ms);

void kb_ui_show_page(struct kb_ui *ui, uint8_t page, uint32_t now_ms);
void kb_ui_invalidate(struct kb_ui *ui);
/* The KB_UI_CHANGED_* bits since the last call. */
uint32_t kb_ui_take_changes(struct kb_ui *ui);

/* The screen row at the middle of a settings row's label, as scrolled now (tests, sim). */
int16_t kb_ui_settings_row_y(const struct kb_ui *ui, uint8_t row);

/* Theme colours, for the firmware's own drawing (0xRRGGBB). */
uint32_t kb_ui_background(const struct kb_ui *ui);

/* Exposed for tests: the effect, mascot and setting value text. */
const char *kb_ui_effect_name(uint8_t effect);
const char *kb_ui_dog_coat_name(uint8_t coat);
const char *kb_ui_dog_pattern_name(uint8_t pattern);
const char *kb_ui_dog_neck_name(uint8_t neck);
const char *kb_ui_dog_head_name(uint8_t head);
void kb_ui_setting_text(const struct kb_ui *ui, uint8_t row, char *buf, size_t size);

#endif /* KB_UI_H_INCLUDED */
