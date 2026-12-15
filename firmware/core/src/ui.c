#include "kb/ui.h"

#include <stdio.h>
#include <string.h>

#include "kb/screen.h"
#include "kb/ui_assets.h"

#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define CLAMP(v, lo, hi) ((v) < (lo) ? (lo) : ((v) > (hi) ? (hi) : (v)))

/* Layout */
#define STATUS_H   36
#define TAB_Y      274
#define TAB_H      (KB_UI_H - TAB_Y)
#define CONTENT_Y  STATUS_H
#define SHEET_TOP  40
#define KNOB_FOCUS_MS 8000u
#define TOAST_MS   4200u
#define RESULT_MS  950u

/* Hit targets: kind << 8 | index */
enum {
    HIT_NONE = 0,
    HIT_TAB,
    HIT_CARD_OPT,
    HIT_CARD_BODY,
    HIT_EFFECT_PREV,
    HIT_EFFECT_NEXT,
    HIT_SLIDER,
    HIT_HUE,
    HIT_SETTING,
    HIT_SETTING_DEC,
    HIT_SETTING_INC,
    HIT_TOAST,
    HIT_INBOX_ROW,
};
#define HIT(kind, i) ((int16_t)(((kind) << 8) | (i)))
#define HIT_KIND(h)  ((h) >> 8)
#define HIT_INDEX(h) ((h) & 0xFF)

struct palette {
    uint32_t bg, surface, surface2, surface3, border, text, muted, faint;
    uint32_t accent, accent_text, accent_soft, ochre, ochre_soft, sage, sage_soft, danger,
        danger_soft, rug, scrim;
};

static const struct palette cream = {
    0xF3EADC, 0xFBF6EE, 0xEFE3D1, 0xE6D5BD, 0xD9C6AB, 0x3A2A1F, 0x6B5544, 0x86705C,
    0xA84A26, 0xFFFAF3, 0xF2D8C6, 0xC4922F, 0xF3E2BB, 0x56693F, 0xDFE5CF, 0xA23A29,
    0xF3D3CB, 0xE8CF9F, 0x2A1F19,
};

static const struct palette den = {
    0x1C1511, 0x261D17, 0x30251D, 0x3B2E24, 0x47382C, 0xF2E6D6, 0xC0AA94, 0xA38D7A,
    0xD9774B, 0x1C1511, 0x4A2C1E, 0xD8AD54, 0x4A3A1C, 0x9CB27A, 0x2F3A22, 0xE0715C,
    0x4A221B, 0x4A3A2B, 0x000000,
};

static const struct palette *pal(const struct kb_ui *ui)
{
    return ui->set.theme == KB_UI_THEME_DEN ? &den : &cream;
}

uint32_t kb_ui_background(const struct kb_ui *ui)
{
    return pal(ui)->bg;
}

static const char *const effect_names[KB_UI_EFFECT_COUNT] = {
    "Solid", "Breathe", "Ember", "Rainbow", "Ripple", "Off",
};

static const uint32_t hues[KB_UI_HUE_COUNT] = {
    0xE07A3F, 0xF2B544, 0x8DB360, 0x5FA8A0, 0x7A8FD0, 0xC77BB0,
};

const char *kb_ui_effect_name(uint8_t effect)
{
    return effect < KB_UI_EFFECT_COUNT ? effect_names[effect] : "?";
}

static const uint8_t sleep_steps[] = {0, 5, 10, 15, 30, 60};

static const char *const setting_labels[KB_UI_SET_COUNT] = {
    "Debounce", "Tapping term", "N-key rollover", "Sleep after", "Screen", "Theme", "AI cards",
};

static bool setting_is_toggle(uint8_t row)
{
    return row == KB_UI_SET_NKRO || row == KB_UI_SET_AGENT;
}

void kb_ui_setting_text(const struct kb_ui *ui, uint8_t row, char *buf, size_t size)
{
    const struct kb_ui_settings *s = &ui->set;
    switch (row) {
    case KB_UI_SET_DEBOUNCE: snprintf(buf, size, "%u ms", s->debounce_ms); break;
    case KB_UI_SET_TAPPING: snprintf(buf, size, "%u ms", s->tapping_term_ms); break;
    case KB_UI_SET_NKRO: snprintf(buf, size, "%s", s->nkro ? "On" : "Off"); break;
    case KB_UI_SET_SLEEP:
        if (s->sleep_min == 0) {
            snprintf(buf, size, "Never");
        } else {
            snprintf(buf, size, "%u min", s->sleep_min);
        }
        break;
    case KB_UI_SET_SCREEN: snprintf(buf, size, "%u%%", s->screen_pct); break;
    case KB_UI_SET_THEME: snprintf(buf, size, "%s", s->theme ? "Den" : "Cream"); break;
    case KB_UI_SET_AGENT: snprintf(buf, size, "%s", s->agent_cards ? "On" : "Off"); break;
    default: snprintf(buf, size, "?"); break;
    }
}

static void copy_str(char *dst, size_t size, const char *src)
{
    size_t n = strlen(src);
    if (n >= size) {
        n = size - 1;
    }
    memcpy(dst, src, n);
    dst[n] = '\0';
}

/* ---- Animation helpers ---- */

static void anim_start(struct kb_ui_anim *a, uint32_t now, uint16_t dur)
{
    a->start = now;
    a->dur = dur ? dur : 1;
}

/* Linear progress 0-256. */
static int progress(const struct kb_ui_anim *a, uint32_t now)
{
    uint32_t el = now - a->start;
    if ((int32_t)el < 0) {
        return 0;
    }
    if (el >= a->dur) {
        return 256;
    }
    return (int)(el * 256u / a->dur);
}

static bool anim_running(const struct kb_ui_anim *a, uint32_t now)
{
    return progress(a, now) < 256;
}

/* Ease-out cubic, 0-256. */
static int ease_out(int t)
{
    int u = 256 - t;
    return 256 - (u * u / 256) * u / 256;
}

/* Ease-out with a little overshoot (back), 0-~280. */
static int ease_back(int t)
{
    /* 1 + c3 (t-1)^3 + c1 (t-1)^2, c1 = 1.70158 */
    long u = t - 256;
    long v = 256 + 691L * u * u / 256 * u / 256 / 256 + 436L * u * u / 256 / 256;
    return (int)v;
}

static int lerp(int a, int b, int t)
{
    return a + (b - a) * t / 256;
}

/* ---- Agent bookkeeping ---- */

static uint32_t source_colour(const struct palette *p, uint8_t source)
{
    switch (source) {
    case KB_AGENT_SRC_CLAUDE: return 0xC4643A;
    case KB_AGENT_SRC_CODEX: return p == &den ? 0x6B5A4C : 0x3A2A1F;
    case KB_AGENT_SRC_ANTIGRAVITY: return 0x56693F;
    default: return p->ochre;
    }
}

static const struct kb_image *source_icon(uint8_t source)
{
    switch (source) {
    case KB_AGENT_SRC_CLAUDE: return &kb_icon_src_claude;
    case KB_AGENT_SRC_CODEX: return &kb_icon_src_codex;
    case KB_AGENT_SRC_ANTIGRAVITY: return &kb_icon_src_antigravity;
    default: return &kb_icon_paw;
    }
}

static struct kb_ui_history *history_add(struct kb_ui *ui, const struct kb_agent_card *c)
{
    memmove(&ui->history[1], &ui->history[0], sizeof(ui->history[0]) * (KB_UI_HISTORY - 1));
    struct kb_ui_history *h = &ui->history[0];
    memset(h, 0, sizeof(*h));
    h->used = true;
    h->source = c->source;
    h->kind = c->kind;
    h->id = c->id;
    h->at_ms = ui->now;
    copy_str(h->title, sizeof(h->title), c->title);
    return h;
}

static struct kb_ui_history *history_find(struct kb_ui *ui, uint16_t id)
{
    for (size_t i = 0; i < KB_UI_HISTORY; i++) {
        if (ui->history[i].used && ui->history[i].id == id) {
            return &ui->history[i];
        }
    }
    return NULL;
}

static bool notify_seen(const struct kb_ui *ui, uint16_t id)
{
    for (size_t i = 0; i < sizeof(ui->seen_notify) / sizeof(ui->seen_notify[0]); i++) {
        if (ui->seen_notify[i] == id + 1u) {
            return true;
        }
    }
    return false;
}

static void finish_card(struct kb_ui *ui, uint8_t outcome, uint8_t choice)
{
    struct kb_ui_history *h = history_find(ui, ui->card.id);
    if (!h) {
        h = history_add(ui, &ui->card);
    }
    h->outcome = outcome;
    if (outcome == 1 && choice < ui->card.option_count) {
        copy_str(h->answer, sizeof(h->answer), ui->card.options[choice]);
    }
    ui->result = outcome;
    ui->result_choice = choice;
    anim_start(&ui->result_anim, ui->now, RESULT_MS);
    ui->dirty = true;
}

/* An approval's deny option is its last one, when it has more than one. */
static bool option_is_deny(const struct kb_agent_card *c, uint8_t i)
{
    return c->kind == KB_AGENT_APPROVE && c->option_count > 1 && i == c->option_count - 1;
}

static void answer(struct kb_ui *ui, uint8_t choice)
{
    if (!ui->card_open || ui->result || choice >= ui->card.option_count) {
        return;
    }
    if (kb_agent_answer(ui->agent, ui->card.id, choice, ui->now) == 0) {
        finish_card(ui, option_is_deny(&ui->card, choice) ? 2 : 1, choice);
    }
}

static void send_back(struct kb_ui *ui)
{
    if (!ui->card_open || ui->result) {
        return;
    }
    if (kb_agent_dismiss(ui->agent, ui->card.id, ui->now) == 0) {
        finish_card(ui, 3, 0);
    }
}

static void sync_agent(struct kb_ui *ui)
{
    struct kb_agent *a = ui->agent;
    if (!a) {
        return;
    }

    /* The card on screen went away without an answer from here. */
    if (ui->card_open && !ui->result && !ui->closing) {
        const struct kb_agent_card *c = NULL;
        for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
            if (a->cards[i].used && a->cards[i].id == ui->card.id) {
                c = &a->cards[i];
            }
        }
        if (!c) {
            /* Answered on the computer. */
            struct kb_ui_history *h = history_find(ui, ui->card.id);
            if (h) {
                h->outcome = 3;
            }
            ui->closing = true;
            anim_start(&ui->close_anim, ui->now, 260);
        } else if (c->state == KB_AGENT_STATE_EXPIRED) {
            finish_card(ui, 4, 0);
        }
    }

    if (!ui->card_open) {
        const struct kb_agent_card *front = kb_agent_front(a);
        if (front) {
            ui->card = *front;
            ui->card_open = true;
            ui->card_sel = front->selected;
            ui->card_scroll = 0;
            ui->result = 0;
            ui->closing = false;
            anim_start(&ui->card_anim, ui->now, 380);
            history_add(ui, front);
            ui->dirty = true;
        }
    }

    const struct kb_agent_card *n = kb_agent_newest_notify(a);
    if (n && !notify_seen(ui, n->id)) {
        ui->seen_notify[ui->seen_next] = (uint16_t)(n->id + 1u);
        ui->seen_next = (uint8_t)((ui->seen_next + 1u) % (sizeof(ui->seen_notify) / sizeof(ui->seen_notify[0])));
        ui->toast = *n;
        ui->toast_open = true;
        anim_start(&ui->toast_anim, ui->now, TOAST_MS);
        history_add(ui, n);
        if (ui->page != KB_UI_INBOX) {
            ui->unread++;
        }
        ui->dirty = true;
    }
}

/* ---- Public API ---- */

void kb_ui_init(struct kb_ui *ui, struct kb_agent *agent, uint32_t now_ms)
{
    memset(ui, 0, sizeof(*ui));
    ui->agent = agent;
    ui->now = now_ms;
    ui->dirty = true;
    ui->press_target = -1;
    snprintf(ui->status.board, sizeof(ui->status.board), "Dachshund70");
    snprintf(ui->status.layer, sizeof(ui->status.layer), "Base");
    ui->status.battery_pct = -1;
    ui->status.transport = KB_TRANSPORT_USB;
    ui->status.poll_hz = 1000;
    ui->set.debounce_ms = 5;
    ui->set.tapping_term_ms = 200;
    ui->set.nkro = true;
    ui->set.sleep_min = 10;
    ui->set.screen_pct = 80;
    ui->set.theme = KB_UI_THEME_CREAM;
    ui->set.agent_cards = true;
    ui->set.effect = 2;
    ui->set.brightness = 70;
    ui->set.speed = 40;
    ui->set.hue = 0;
    ui->splash.start = now_ms;
    ui->splash.dur = 1;
    ui->page_anim.start = now_ms;
    ui->page_anim.dur = 1;
}

void kb_ui_splash(struct kb_ui *ui, uint16_t ms, uint32_t now_ms)
{
    anim_start(&ui->splash, now_ms, ms);
    ui->dirty = true;
}

void kb_ui_invalidate(struct kb_ui *ui)
{
    ui->dirty = true;
}

uint32_t kb_ui_take_changes(struct kb_ui *ui)
{
    uint32_t c = ui->changes;
    ui->changes = 0;
    return c;
}

bool kb_ui_wants_knob(const struct kb_ui *ui, uint32_t now_ms)
{
    return (ui->card_open && !ui->result) || (int32_t)(ui->knob_until - now_ms) > 0;
}

void kb_ui_show_page(struct kb_ui *ui, uint8_t page, uint32_t now_ms)
{
    if (page >= KB_UI_PAGE_COUNT || page == ui->page) {
        return;
    }
    ui->page_dir = (int8_t)(page > ui->page ? 1 : -1);
    ui->prev_page = ui->page;
    ui->page = page;
    ui->editing = false;
    anim_start(&ui->page_anim, now_ms, 300);
    if (page == KB_UI_INBOX) {
        ui->unread = 0;
    }
    ui->dirty = true;
}

bool kb_ui_tick(struct kb_ui *ui, uint32_t now_ms)
{
    ui->now = now_ms;
    sync_agent(ui);

    bool animating = false;

    if (ui->result && !anim_running(&ui->result_anim, now_ms) && !ui->closing) {
        ui->closing = true;
        anim_start(&ui->close_anim, now_ms, 280);
    }
    if (ui->closing && !anim_running(&ui->close_anim, now_ms)) {
        ui->card_open = false;
        ui->closing = false;
        ui->result = 0;
        ui->dirty = true;
        sync_agent(ui); /* the next card, if any */
    }
    if (ui->toast_open && !anim_running(&ui->toast_anim, now_ms)) {
        ui->toast_open = false;
        ui->dirty = true;
    }

    animating |= anim_running(&ui->splash, now_ms);
    animating |= anim_running(&ui->page_anim, now_ms);
    animating |= ui->card_open; /* countdown bar and seconds */
    animating |= ui->toast_open;
    animating |= anim_running(&ui->press_anim, now_ms);
    if (ui->page == KB_UI_LIGHTS && ui->set.effect != 0 && ui->set.effect != 5) {
        animating = true; /* the live preview */
    }

    bool redraw = ui->dirty || animating;
    ui->dirty = false;
    return redraw;
}

/* ---- Drawing ---- */

static void draw_badge(struct kb_gfx *g, const struct palette *p, uint8_t source, int16_t cx,
                       int16_t cy, int16_t r, uint8_t alpha)
{
    kb_gfx_circle(g, cx, cy, r, source_colour(p, source), alpha);
    const struct kb_image *ic = source_icon(source);
    kb_gfx_image(g, ic, (int16_t)(cx - ic->w / 2), (int16_t)(cy - ic->h / 2), 0xFFFAF3, alpha);
}

static void draw_status_bar(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    kb_gfx_image(g, &kb_icon_logo_28, 10, 4, 0, 255);
    kb_gfx_text(g, &kb_font_body_bold, 44, 8, "Doghouse", SIZE_MAX, p->text, 255);

    int16_t x = KB_UI_W - 12;
    if (ui->status.transport != KB_TRANSPORT_NONE) {
        const char *t = ui->status.transport == KB_TRANSPORT_USB   ? "USB"
                        : ui->status.transport == KB_TRANSPORT_BLE ? "BT"
                                                                    : "2.4G";
        x = (int16_t)(x - kb_gfx_text_width(&kb_font_small, t, SIZE_MAX));
        kb_gfx_text(g, &kb_font_small, x, 11, t, SIZE_MAX, p->muted, 255);
    }
    if (ui->status.locks & KB_LOCK_CAPS) {
        x = (int16_t)(x - 30);
        kb_gfx_round_rect(g, x, 9, 24, 18, 6, p->accent, 255);
        kb_gfx_text_center(g, &kb_font_small, (int16_t)(x + 12), 10, "A", p->accent_text, 255);
    }
    if (kb_ui_wants_knob(ui, ui->now) && !ui->card_open) {
        x = (int16_t)(x - 22);
        kb_gfx_round_outline(g, x, 10, 16, 16, 8, 2, p->accent, 255);
        kb_gfx_circle(g, (int16_t)(x + 8), 18, 3, p->accent, 255);
    }
}

static const struct kb_image *tab_icons[KB_UI_PAGE_COUNT] = {
    &kb_icon_home, &kb_icon_lights, &kb_icon_settings, &kb_icon_inbox,
};
static const char *const tab_names[KB_UI_PAGE_COUNT] = {"Home", "Lights", "Settings", "Inbox"};

static void draw_tab_bar(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    kb_gfx_fill(g, 0, TAB_Y, KB_UI_W, TAB_H, p->surface, 255);
    kb_gfx_fill(g, 0, TAB_Y, KB_UI_W, 1, p->border, 255);

    /* The active pill slides between tabs. */
    int t = ease_out(progress(&ui->page_anim, ui->now));
    int pill_x = lerp(ui->prev_page * 60 + 8, ui->page * 60 + 8, t);
    kb_gfx_round_rect(g, (int16_t)pill_x, TAB_Y + 5, 44, 26, 13, p->accent_soft, 255);

    for (int i = 0; i < KB_UI_PAGE_COUNT; i++) {
        int16_t cx = (int16_t)(i * 60 + 30);
        bool active = i == ui->page;
        uint32_t c = active ? p->accent : p->faint;
        kb_gfx_image(g, tab_icons[i], (int16_t)(cx - 10), TAB_Y + 8, c, 255);
        kb_gfx_text_center(g, &kb_font_small, cx, TAB_Y + 31, tab_names[i],
                           active ? p->text : p->faint, 255);
        if (i == KB_UI_INBOX && (ui->unread || kb_agent_pending(ui->agent))) {
            unsigned n = ui->unread;
            kb_gfx_circle(g, (int16_t)(cx + 11), TAB_Y + 9, 7, p->accent, 255);
            if (n) {
                char b[4];
                snprintf(b, sizeof(b), "%u", MIN(n, 9u));
                kb_gfx_text_center(g, &kb_font_small, (int16_t)(cx + 11), TAB_Y + 1, b,
                                   p->accent_text, 255);
            }
        }
    }
}

static void tile(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y, int16_t w,
                 const char *label, const char *value, uint32_t dot)
{
    kb_gfx_shadow(g, x, y, w, 52, 12, 3, 0x3A2A1F, 12);
    kb_gfx_round_rect(g, x, y, w, 52, 12, p->surface, 255);
    kb_gfx_text(g, &kb_font_small, (int16_t)(x + 10), (int16_t)(y + 8), label, SIZE_MAX, p->muted,
                255);
    int16_t vx = (int16_t)(x + 10);
    if (dot) {
        kb_gfx_circle(g, (int16_t)(vx + 4), (int16_t)(y + 35), 4, dot, 255);
        vx = (int16_t)(vx + 12);
    }
    kb_gfx_text_fit(g, &kb_font_body_bold, vx, (int16_t)(y + 25), value,
                    (int16_t)(w - (vx - x) - 6), p->text, 255);
}

static const uint32_t layer_colours[4] = {0xB4532D, 0x667A4C, 0xC4922F, 0x7A5C8A};

static void draw_home(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int dx)
{
    int16_t y = CONTENT_Y;
    kb_gfx_round_rect(g, (int16_t)(dx + 50), (int16_t)(y + 80), 140, 14, 7, p->rug, 255);
    const struct kb_image *dog = ui->status.wpm == 0 && ui->now > 60000u ? &kb_icon_dog_sleep_120
                                                                        : &kb_icon_dog_120;
    kb_gfx_image(g, dog, (int16_t)(dx + 60), (int16_t)(y + 26), 0, 255);

    kb_gfx_text_center(g, &kb_font_title, (int16_t)(dx + 120), (int16_t)(y + 100),
                       ui->status.board, p->text, 255);
    char owner[40];
    if (ui->status.owner[0]) {
        snprintf(owner, sizeof(owner), "%s's board", ui->status.owner);
    } else {
        snprintf(owner, sizeof(owner), "Doghouse Boards");
    }
    kb_gfx_text_center(g, &kb_font_small, (int16_t)(dx + 120), (int16_t)(y + 128), owner, p->muted,
                       255);

    char wpm[8];
    snprintf(wpm, sizeof(wpm), "%u", ui->status.wpm);
    tile(g, p, (int16_t)(dx + 10), (int16_t)(y + 148), 72, "Layer", ui->status.layer,
         layer_colours[ui->status.layer_index & 3u]);
    tile(g, p, (int16_t)(dx + 88), (int16_t)(y + 148), 56, "WPM", wpm, 0);
    tile(g, p, (int16_t)(dx + 150), (int16_t)(y + 148), 80, "Lights",
         kb_ui_effect_name(ui->set.effect), hues[ui->set.hue % KB_UI_HUE_COUNT]);

    /* Chips */
    char rate[24];
    snprintf(rate, sizeof(rate), "USB %c %u Hz", (char)KB_CHAR_U2022, ui->status.poll_hz);
    int16_t cy = (int16_t)(y + 210);
    int16_t cx = (int16_t)(dx + 10);
    int16_t w = (int16_t)(kb_gfx_text_width(&kb_font_small, rate, SIZE_MAX) + 20);
    kb_gfx_round_rect(g, cx, cy, w, 22, 11, p->surface2, 255);
    kb_gfx_text(g, &kb_font_small, (int16_t)(cx + 10), (int16_t)(cy + 3), rate, SIZE_MAX, p->muted,
                255);
    cx = (int16_t)(cx + w + 6);
    static const struct {
        uint8_t bit;
        const char *name;
    } locks[] = {{KB_LOCK_CAPS, "Caps"}, {KB_LOCK_NUM, "Num"}};
    for (size_t i = 0; i < 2; i++) {
        bool on = ui->status.locks & locks[i].bit;
        int16_t lw = (int16_t)(kb_gfx_text_width(&kb_font_small, locks[i].name, SIZE_MAX) + 20);
        kb_gfx_round_rect(g, cx, cy, lw, 22, 11, on ? p->accent : p->surface2, 255);
        kb_gfx_text(g, &kb_font_small, (int16_t)(cx + 10), (int16_t)(cy + 3), locks[i].name,
                    SIZE_MAX, on ? p->accent_text : p->faint, 255);
        cx = (int16_t)(cx + lw + 6);
    }
}

/* The lights preview colour of key (col, row). */
static uint32_t effect_colour(const struct kb_ui *ui, int col, int row)
{
    uint32_t base = hues[ui->set.hue % KB_UI_HUE_COUNT];
    uint32_t t = ui->now * (uint32_t)(20 + ui->set.speed * 3) / 100u; /* phase in ms-ish */
    uint32_t c = base;
    switch (ui->set.effect) {
    case 0: break;
    case 1: { /* breathe */
        int ph = (int)((t / 4u) % 512u);
        int v = ph < 256 ? ph : 511 - ph;
        c = kb_gfx_mix(0x000000, base, (uint8_t)(60 + v * 195 / 255));
        break;
    }
    case 2: { /* ember: warm wave across */
        int ph = (int)(((t / 3u) + (uint32_t)col * 40u + (uint32_t)row * 25u) % 512u);
        int v = ph < 256 ? ph : 511 - ph;
        c = kb_gfx_mix(0xB4381E, 0xF5B347, (uint8_t)v);
        break;
    }
    case 3: { /* rainbow */
        int ph = (int)(((t / 3u) + (uint32_t)col * 26u) % 1536u);
        int seg = ph / 256, f = ph % 256;
        int up = f, dn = 255 - f;
        int r, gg, b;
        switch (seg) {
        case 0: r = 255; gg = up; b = 0; break;
        case 1: r = dn; gg = 255; b = 0; break;
        case 2: r = 0; gg = 255; b = up; break;
        case 3: r = 0; gg = dn; b = 255; break;
        case 4: r = up; gg = 0; b = 255; break;
        default: r = 255; gg = 0; b = dn; break;
        }
        c = ((uint32_t)r << 16) | ((uint32_t)gg << 8) | (uint32_t)b;
        break;
    }
    case 4: { /* ripple from the centre */
        int dxk = col - 5, dyk = row - 1;
        int d = (int)kb_gfx_isqrt((uint32_t)(dxk * dxk * 4 + dyk * dyk * 9)) * 30;
        int ph = (int)((t / 2u + 10000u - (uint32_t)d) % 400u);
        int v = ph < 120 ? 255 - ph * 2 : 0;
        c = kb_gfx_mix(kb_gfx_mix(0x000000, base, 50), base, (uint8_t)MAX(0, v));
        break;
    }
    default: c = 0x000000; break;
    }
    return kb_gfx_mix(0x1A1310, c, (uint8_t)(40 + ui->set.brightness * 215 / 100));
}

static void focus_ring(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y, int16_t w,
                       int16_t h, int16_t r)
{
    kb_gfx_round_outline(g, (int16_t)(x - 3), (int16_t)(y - 3), (int16_t)(w + 6),
                         (int16_t)(h + 6), (int16_t)(r + 3), 2, p->accent, 255);
}

static void slider(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y, int16_t w,
                   uint8_t value, bool focused, bool editing)
{
    kb_gfx_round_rect(g, x, (int16_t)(y - 3), w, 6, 3, p->surface3, 255);
    int16_t fill = (int16_t)(w * value / 100);
    kb_gfx_round_rect(g, x, (int16_t)(y - 3), MAX(fill, 6), 6, 3, p->accent, 255);
    int16_t kx = (int16_t)(x + fill);
    kb_gfx_shadow(g, (int16_t)(kx - 9), (int16_t)(y - 9), 18, 18, 9, 3, 0x3A2A1F, 40);
    kb_gfx_circle(g, kx, y, 9, editing ? p->accent : p->surface, 255);
    kb_gfx_round_outline(g, (int16_t)(kx - 9), (int16_t)(y - 9), 18, 18, 9, 2,
                         focused ? p->accent : p->border, 255);
}

static void draw_lights(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int dx)
{
    int16_t y = CONTENT_Y;
    bool knob = kb_ui_wants_knob(ui, ui->now);
    uint8_t f = ui->focus[KB_UI_LIGHTS];

    kb_gfx_text(g, &kb_font_title, (int16_t)(dx + 16), (int16_t)(y + 4), "Lights", SIZE_MAX,
                p->text, 255);
    kb_gfx_text(g, &kb_font_small, (int16_t)(dx + 98), (int16_t)(y + 12), "per-key RGB",
                SIZE_MAX, p->faint, 255);

    /* Mini keyboard preview */
    int16_t px0 = (int16_t)(dx + 12), py0 = (int16_t)(y + 36);
    kb_gfx_round_rect(g, px0, py0, 216, 58, 12, 0x2A1F19, 255);
    for (int row = 0; row < 3; row++) {
        for (int col = 0; col < 10; col++) {
            int16_t kx = (int16_t)(px0 + 9 + col * 20 + (row == 1 ? 4 : row == 2 ? 8 : 0));
            if (row > 0 && col == 9) {
                continue;
            }
            int16_t ky = (int16_t)(py0 + 7 + row * 16);
            uint32_t c = effect_colour(ui, col, row);
            kb_gfx_round_rect(g, kx, ky, 17, 13, 3, c, 255);
            kb_gfx_round_rect(g, (int16_t)(kx + 2), (int16_t)(ky + 1), 13, 8, 2,
                              kb_gfx_mix(c, 0xFFFFFF, 50), 255);
        }
    }

    /* Effect picker */
    int16_t ey = (int16_t)(y + 104);
    kb_gfx_round_rect(g, (int16_t)(dx + 12), ey, 216, 36, 12, p->surface, 255);
    if (knob && f == 0) {
        focus_ring(g, p, (int16_t)(dx + 12), ey, 216, 36, 12);
    }
    kb_gfx_image(g, &kb_icon_chev_l, (int16_t)(dx + 20), (int16_t)(ey + 8), p->muted, 255);
    kb_gfx_image(g, &kb_icon_chev_r, (int16_t)(dx + 200), (int16_t)(ey + 8), p->muted, 255);
    kb_gfx_text_center(g, &kb_font_body_bold, (int16_t)(dx + 120), (int16_t)(ey + 8),
                       kb_ui_effect_name(ui->set.effect), p->text, 255);

    char v[8];
    static const char *const names[2] = {"Brightness", "Speed"};
    uint8_t vals[2] = {ui->set.brightness, ui->set.speed};
    for (int i = 0; i < 2; i++) {
        int16_t ly = (int16_t)(y + 148 + i * 38);
        kb_gfx_text(g, &kb_font_small, (int16_t)(dx + 16), ly, names[i], SIZE_MAX, p->muted, 255);
        snprintf(v, sizeof(v), "%u%%", vals[i]);
        int16_t vw = kb_gfx_text_width(&kb_font_small, v, SIZE_MAX);
        kb_gfx_text(g, &kb_font_small, (int16_t)(dx + 224 - vw), ly, v, SIZE_MAX, p->text, 255);
        slider(g, p, (int16_t)(dx + 22), (int16_t)(ly + 24), 196, vals[i], knob && f == 1 + i,
               knob && f == 1 + i && ui->editing);
    }

    /* Colour swatches */
    int16_t sy = (int16_t)(y + 228);
    for (int i = 0; i < KB_UI_HUE_COUNT; i++) {
        int16_t cx = (int16_t)(dx + 30 + i * 36);
        bool sel = i == ui->set.hue;
        if (sel) {
            kb_gfx_round_outline(g, (int16_t)(cx - 13), (int16_t)(sy - 13), 26, 26, 13, 2,
                                 knob && f == 3 ? p->accent : p->text, 255);
        }
        kb_gfx_circle(g, cx, sy, 9, hues[i], 255);
    }
}

static void toggle(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y, bool on)
{
    kb_gfx_round_rect(g, x, y, 36, 20, 10, on ? p->sage : p->surface3, 255);
    kb_gfx_circle(g, (int16_t)(on ? x + 26 : x + 10), (int16_t)(y + 10), 8, 0xFFFCF7, 255);
}

static void draw_settings(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                          int dx)
{
    int16_t y = CONTENT_Y;
    bool knob = kb_ui_wants_knob(ui, ui->now);
    uint8_t f = ui->focus[KB_UI_SETTINGS];

    kb_gfx_text(g, &kb_font_title, (int16_t)(dx + 16), (int16_t)(y + 4), "Settings", SIZE_MAX,
                p->text, 255);
    for (int i = 0; i < KB_UI_SET_COUNT; i++) {
        int16_t ry = (int16_t)(y + 36 + i * 29);
        bool focused = knob && f == i;
        if (focused) {
            kb_gfx_round_rect(g, (int16_t)(dx + 8), ry, 224, 28, 9,
                              ui->editing ? p->accent_soft : p->surface2, 255);
        } else if (i > 0) {
            kb_gfx_fill(g, (int16_t)(dx + 16), ry, 208, 1, p->border, 160);
        }
        kb_gfx_text(g, &kb_font_body, (int16_t)(dx + 16), (int16_t)(ry + 5), setting_labels[i],
                    SIZE_MAX, p->text, 255);
        if (setting_is_toggle((uint8_t)i)) {
            bool on = i == KB_UI_SET_NKRO ? ui->set.nkro : ui->set.agent_cards;
            toggle(g, p, (int16_t)(dx + 188), (int16_t)(ry + 4), on);
            continue;
        }
        char v[16];
        kb_ui_setting_text(ui, (uint8_t)i, v, sizeof(v));
        int16_t vw = kb_gfx_text_width(&kb_font_body_bold, v, SIZE_MAX);
        int16_t vx = (int16_t)(dx + 224 - vw);
        if (focused && ui->editing) {
            vx = (int16_t)(dx + 204 - vw);
            kb_gfx_image(g, &kb_icon_chev_l, (int16_t)(vx - 22), (int16_t)(ry + 4), p->accent, 255);
            kb_gfx_image(g, &kb_icon_chev_r, (int16_t)(dx + 208), (int16_t)(ry + 4), p->accent,
                         255);
        }
        kb_gfx_text(g, &kb_font_body_bold, vx, (int16_t)(ry + 5), v, SIZE_MAX,
                    focused ? p->accent : p->muted, 255);
    }
}

static void ago(char *buf, size_t size, uint32_t ms)
{
    uint32_t s = ms / 1000u;
    if (s < 60u) {
        snprintf(buf, size, "now");
    } else if (s < 3600u) {
        snprintf(buf, size, "%um", (unsigned)(s / 60u));
    } else {
        snprintf(buf, size, "%uh", (unsigned)(s / 3600u));
    }
}

static const char *outcome_text(const struct kb_ui_history *h)
{
    switch (h->outcome) {
    case 1: return h->kind == KB_AGENT_CHOICE ? h->answer : "Allowed";
    case 2: return "Denied";
    case 3: return "On your computer";
    case 4: return "Timed out";
    default: return h->kind == KB_AGENT_NOTIFY ? NULL : "Waiting";
    }
}

static void draw_inbox(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int dx)
{
    int16_t y = CONTENT_Y;
    bool knob = kb_ui_wants_knob(ui, ui->now);
    kb_gfx_text(g, &kb_font_title, (int16_t)(dx + 16), (int16_t)(y + 4), "Inbox", SIZE_MAX, p->text,
                255);

    int count = 0;
    for (int i = 0; i < KB_UI_HISTORY; i++) {
        count += ui->history[i].used;
    }
    if (count == 0) {
        kb_gfx_round_rect(g, (int16_t)(dx + 50), (int16_t)(y + 108), 140, 14, 7, p->rug, 255);
        kb_gfx_image(g, &kb_icon_dog_sleep_120, (int16_t)(dx + 60), (int16_t)(y + 54), 0, 255);
        kb_gfx_text_center(g, &kb_font_title, (int16_t)(dx + 120), (int16_t)(y + 136), "All quiet",
                           p->text, 255);
        kb_gfx_text_center(g, &kb_font_small, (int16_t)(dx + 120), (int16_t)(y + 166),
                           "Messages from your AI tools", p->muted, 255);
        kb_gfx_text_center(g, &kb_font_small, (int16_t)(dx + 120), (int16_t)(y + 182),
                           "will land here.", p->muted, 255);
        return;
    }
    char n[24];
    snprintf(n, sizeof(n), "%d recent", count);
    kb_gfx_text(g, &kb_font_small, (int16_t)(dx + 84), (int16_t)(y + 12), n, SIZE_MAX, p->faint,
                255);

    for (int i = 0; i < MIN(count, 5); i++) {
        const struct kb_ui_history *h = &ui->history[i];
        int16_t ry = (int16_t)(y + 36 + i * 46);
        kb_gfx_round_rect(g, (int16_t)(dx + 8), ry, 224, 42, 12, p->surface, 255);
        if (knob && ui->focus[KB_UI_INBOX] == i) {
            focus_ring(g, p, (int16_t)(dx + 8), ry, 224, 42, 12);
        }
        draw_badge(g, p, h->source, (int16_t)(dx + 30), (int16_t)(ry + 21), 14, 255);
        kb_gfx_text_fit(g, &kb_font_body_bold, (int16_t)(dx + 52), (int16_t)(ry + 3), h->title, 172,
                        p->text, 255);
        char sub[64], when[8];
        ago(when, sizeof(when), ui->now - h->at_ms);
        const char *o = outcome_text(h);
        if (o) {
            snprintf(sub, sizeof(sub), "%s %c %s %c %s", kb_agent_source_name(h->source),
                     (char)KB_CHAR_U2022, o, (char)KB_CHAR_U2022, when);
        } else {
            snprintf(sub, sizeof(sub), "%s %c %s", kb_agent_source_name(h->source),
                     (char)KB_CHAR_U2022, when);
        }
        uint32_t sc = h->outcome == 2 ? p->danger : (h->outcome == 1 ? p->sage : p->muted);
        kb_gfx_text_fit(g, &kb_font_small, (int16_t)(dx + 52), (int16_t)(ry + 22), sub, 172, sc,
                        255);
    }
}

static void draw_page(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                      uint8_t page, int dx)
{
    switch (page) {
    case KB_UI_HOME: draw_home(ui, g, p, dx); break;
    case KB_UI_LIGHTS: draw_lights(ui, g, p, dx); break;
    case KB_UI_SETTINGS: draw_settings(ui, g, p, dx); break;
    default: draw_inbox(ui, g, p, dx); break;
    }
}

/* Card geometry, shared by drawing and hit testing. */
struct card_layout {
    int16_t sheet_y;
    int16_t title_y, title_lines;
    int16_t body_y, body_h, body_lines, line_h;
    int16_t opt_x[KB_AGENT_MAX_OPTIONS], opt_y[KB_AGENT_MAX_OPTIONS];
    int16_t opt_w[KB_AGENT_MAX_OPTIONS], opt_h;
    int16_t bar_y;
};

static const struct kb_font *body_font(const struct kb_agent_card *c)
{
    return (c->flags & KB_AGENT_FLAG_MONO) ? &kb_font_mono : &kb_font_body;
}

/* The body's wrap width: the monospaced body leaves room for its "$". */
static int16_t body_width(const struct kb_agent_card *c)
{
    return (int16_t)((c->flags & KB_AGENT_FLAG_MONO) ? 182 : 192);
}

static void card_layout(const struct kb_ui *ui, struct card_layout *L, int16_t sheet_y)
{
    const struct kb_agent_card *c = &ui->card;
    memset(L, 0, sizeof(*L));
    L->sheet_y = sheet_y;
    /* Everything moves with the sheet as it slides in and out. */
    int16_t shift = (int16_t)(sheet_y - SHEET_TOP);
    L->bar_y = (int16_t)(KB_UI_H - 4 + shift);
    L->title_y = (int16_t)(sheet_y + 60);
    L->title_lines = (int16_t)MIN(2, MAX(1, kb_gfx_wrap_count(&kb_font_title, c->title, 204)));

    /* Options from the bottom up */
    int16_t bottom = (int16_t)(KB_UI_H - 14 + shift);
    int n = c->option_count;
    if (c->kind == KB_AGENT_CHOICE) {
        L->opt_h = 32;
        for (int i = n - 1; i >= 0; i--) {
            bottom = (int16_t)(bottom - L->opt_h);
            L->opt_x[i] = 14;
            L->opt_w[i] = 212;
            L->opt_y[i] = bottom;
            bottom = (int16_t)(bottom - 5);
        }
    } else if (n > 0) {
        L->opt_h = 42;
        if (n <= 2) {
            bottom = (int16_t)(bottom - L->opt_h);
            if (n == 1) {
                L->opt_x[0] = 14;
                L->opt_w[0] = 212;
                L->opt_y[0] = bottom;
            } else { /* deny left, allow right */
                L->opt_x[1] = 14;
                L->opt_w[1] = 102;
                L->opt_y[1] = bottom;
                L->opt_x[0] = 124;
                L->opt_w[0] = 102;
                L->opt_y[0] = bottom;
            }
        } else {
            int16_t row2 = (int16_t)(bottom - L->opt_h);
            int16_t row1 = (int16_t)(row2 - 8 - L->opt_h);
            if (n == 3) {
                L->opt_x[0] = 14; L->opt_w[0] = 212; L->opt_y[0] = row1;
                L->opt_x[1] = 14; L->opt_w[1] = 102; L->opt_y[1] = row2;
                L->opt_x[2] = 124; L->opt_w[2] = 102; L->opt_y[2] = row2;
            } else {
                L->opt_x[0] = 124; L->opt_w[0] = 102; L->opt_y[0] = row1;
                L->opt_x[1] = 14; L->opt_w[1] = 102; L->opt_y[1] = row1;
                L->opt_x[2] = 124; L->opt_w[2] = 102; L->opt_y[2] = row2;
                L->opt_x[3] = 14; L->opt_w[3] = 102; L->opt_y[3] = row2;
            }
            bottom = row1;
        }
        bottom = (int16_t)(bottom - 4);
    }

    L->body_y = (int16_t)(L->title_y + L->title_lines * 26 + 8);
    L->line_h = (int16_t)((c->flags & KB_AGENT_FLAG_MONO) ? 16 : 19);
    int16_t avail = (int16_t)(bottom - 6 - L->body_y);
    int need = c->body[0] ? kb_gfx_wrap_count(body_font(c), c->body, body_width(c)) : 0;
    int fit = MAX(0, (avail - 12) / L->line_h);
    L->body_lines = (int16_t)MIN(need, fit);
    L->body_h = (int16_t)(L->body_lines ? L->body_lines * L->line_h + 12 : 0);
    if (!c->body[0]) {
        L->body_h = 0;
    }
}

static int16_t sheet_y_now(const struct kb_ui *ui)
{
    int t = ease_out(progress(&ui->card_anim, ui->now));
    int y = lerp(KB_UI_H, SHEET_TOP, t);
    if (ui->closing) {
        int c = ease_out(progress(&ui->close_anim, ui->now));
        y = lerp(SHEET_TOP, KB_UI_H + 10, c);
    }
    return (int16_t)y;
}

static void option_button(struct kb_gfx *g, const struct palette *p, const struct kb_agent_card *c,
                          uint8_t i, int16_t x, int16_t y, int16_t w, int16_t h, bool sel,
                          bool knob, bool pressed)
{
    bool deny = option_is_deny(c, i);
    bool primary = c->kind == KB_AGENT_APPROVE && i == 0;
    uint32_t fill, text;
    int16_t yy = (int16_t)(y + (pressed ? 2 : 0));

    if (c->kind == KB_AGENT_CHOICE) {
        fill = sel ? p->accent_soft : p->surface2;
        text = p->text;
        kb_gfx_round_rect(g, x, yy, w, h, 12, fill, 255);
        if (sel) {
            kb_gfx_round_outline(g, x, yy, w, h, 12, 2, p->accent, 255);
        }
        kb_gfx_round_outline(g, (int16_t)(x + 10), (int16_t)(yy + h / 2 - 8), 16, 16, 8, 2,
                             sel ? p->accent : p->faint, 255);
        if (sel) {
            kb_gfx_circle(g, (int16_t)(x + 18), (int16_t)(yy + h / 2), 4, p->accent, 255);
        }
        kb_gfx_text_fit(g, &kb_font_body_bold, (int16_t)(x + 34), (int16_t)(yy + h / 2 - 10),
                        c->options[i], (int16_t)(w - 44), text, 255);
        return;
    }

    if (primary) {
        fill = (c->flags & KB_AGENT_FLAG_DANGER) ? p->danger : p->sage;
        text = 0xFFFAF3;
        kb_gfx_shadow(g, x, yy, w, h, 14, 4, fill, 40);
        kb_gfx_round_rect(g, x, yy, w, h, 14, fill, 255);
    } else if (deny) {
        text = p->danger;
        kb_gfx_round_rect(g, x, yy, w, h, 14, p->surface, 255);
        kb_gfx_round_outline(g, x, yy, w, h, 14, 2, p->danger, 255);
    } else {
        text = p->text;
        kb_gfx_round_rect(g, x, yy, w, h, 14, p->surface3, 255);
    }
    if (sel && knob) {
        focus_ring(g, p, x, yy, w, h, 14);
    }
    const struct kb_image *ic = primary ? &kb_icon_check : (deny ? &kb_icon_cross : NULL);
    const struct kb_font *f = &kb_font_body_bold;
    int16_t tw = kb_gfx_text_width(f, c->options[i], SIZE_MAX);
    if (tw > w - 12) { /* a long label ("Always allow") in a half-width button */
        f = &kb_font_small;
        tw = kb_gfx_text_width(f, c->options[i], SIZE_MAX);
    }
    int16_t total = (int16_t)(tw + (ic ? 26 : 0));
    if (total > w - 12) {
        ic = NULL;
        total = tw;
    }
    int16_t sx = (int16_t)(x + (w - MIN(total, w - 12)) / 2);
    if (ic) {
        kb_gfx_image(g, ic, sx, (int16_t)(yy + h / 2 - 11), text, 255);
        sx = (int16_t)(sx + 26);
    }
    kb_gfx_text_fit(g, f, sx, (int16_t)(yy + h / 2 - (f == &kb_font_small ? 8 : 10)), c->options[i],
                    (int16_t)(w - 12), text, 255);
}

static void draw_card(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    const struct kb_agent_card *c = &ui->card;
    int16_t sy = sheet_y_now(ui);
    int open = (KB_UI_H - sy) * 256 / (KB_UI_H - SHEET_TOP);
    open = CLAMP(open, 0, 256);

    kb_gfx_fill(g, 0, 0, KB_UI_W, KB_UI_H, p->scrim, (uint8_t)(open * 140 / 256));
    kb_gfx_shadow(g, 0, sy, KB_UI_W, KB_UI_H - sy + 30, 22, 8, 0x000000, 60);
    kb_gfx_round_rect_top(g, 0, sy, KB_UI_W, (int16_t)(KB_UI_H - sy + 30), 22, p->surface, 255);
    kb_gfx_round_rect(g, 102, (int16_t)(sy + 8), 36, 4, 2, p->border, 255);

    struct card_layout L;
    card_layout(ui, &L, sy);

    /* Header: badge, source, detail, seconds left */
    draw_badge(g, p, c->source, 34, (int16_t)(sy + 36), 17, 255);
    kb_gfx_text(g, &kb_font_body_bold, 60, (int16_t)(sy + 17), kb_agent_source_name(c->source),
                SIZE_MAX, p->text, 255);
    if (c->detail[0]) {
        kb_gfx_text_fit(g, &kb_font_small, 60, (int16_t)(sy + 37), c->detail, 128, p->muted, 255);
    }
    int32_t left_ms = (int32_t)(c->deadline_ms - ui->now);
    if (ui->result) {
        left_ms = MAX(0, (int32_t)(c->deadline_ms - ui->result_anim.start));
    }
    int secs = (int)((MAX(0, left_ms) + 999) / 1000);
    char s[16];
    snprintf(s, sizeof(s), "%ds", MIN(secs, 999));
    int16_t swd = kb_gfx_text_width(&kb_font_small, s, SIZE_MAX);
    int16_t pill_w = (int16_t)(swd + 30);
    uint32_t warn = secs <= 10 ? p->danger : p->muted;
    kb_gfx_round_rect(g, (int16_t)(226 - pill_w), (int16_t)(sy + 18), pill_w, 22, 11, p->surface2,
                      255);
    kb_gfx_image(g, &kb_icon_clock, (int16_t)(226 - pill_w + 4), (int16_t)(sy + 19), warn, 255);
    kb_gfx_text(g, &kb_font_small, (int16_t)(226 - swd - 9), (int16_t)(sy + 21), s, SIZE_MAX, warn,
                255);

    /* Title */
    kb_gfx_text_wrapped(g, &kb_font_title, 18, L.title_y, c->title, 204, 0, L.title_lines, 26,
                        (c->flags & KB_AGENT_FLAG_DANGER) ? p->danger : p->text, 255);

    /* Body */
    if (L.body_h > 0) {
        bool mono = c->flags & KB_AGENT_FLAG_MONO;
        uint32_t box = mono ? 0x2A1F19 : p->surface2;
        uint32_t ink = mono ? 0xF2E6D6 : p->text;
        kb_gfx_round_rect(g, 14, L.body_y, 212, L.body_h, 12, box, 255);
        if (mono) {
            kb_gfx_text(g, &kb_font_mono, 24, (int16_t)(L.body_y + 6), "$", 1, 0xD9774B, 255);
        }
        kb_gfx_set_clip(g, 14, L.body_y, 212, L.body_h);
        kb_gfx_text_wrapped(g, body_font(c), (int16_t)(mono ? 34 : 24), (int16_t)(L.body_y + 6),
                            c->body, body_width(c), ui->card_scroll, L.body_lines,
                            L.line_h, ink, 255);
        kb_gfx_reset_clip(g);
        int total = kb_gfx_wrap_count(body_font(c), c->body, body_width(c));
        if (total > L.body_lines && L.body_lines > 0) {
            int16_t track = (int16_t)(L.body_h - 12);
            int16_t th = (int16_t)MAX(10, track * L.body_lines / total);
            int16_t ty = (int16_t)(L.body_y + 6 +
                                   (track - th) * ui->card_scroll / MAX(1, total - L.body_lines));
            kb_gfx_round_rect(g, 219, ty, 3, th, 1, mono ? 0x8F7A66 : p->faint, 255);
        }
    }

    /* Options */
    bool knob = kb_ui_wants_knob(ui, ui->now);
    for (uint8_t i = 0; i < c->option_count; i++) {
        bool pressed = ui->touching && ui->press_target == HIT(HIT_CARD_OPT, i);
        option_button(g, p, c, i, L.opt_x[i], L.opt_y[i], L.opt_w[i], L.opt_h, i == ui->card_sel,
                      knob, pressed);
    }

    /* Countdown bar */
    uint32_t total_ms = (uint32_t)c->timeout_s * 1000u;
    int32_t bw = (int32_t)(KB_UI_W * (int64_t)MAX(0, left_ms) / (int64_t)MAX(1u, total_ms));
    uint32_t bc = secs <= 10 ? p->danger : (secs <= 20 ? p->ochre : p->sage);
    kb_gfx_fill(g, 0, L.bar_y, KB_UI_W, 4, p->surface3, 255);
    kb_gfx_fill(g, 0, L.bar_y, (int16_t)bw, 4, bc, 255);

    /* Result stamp */
    if (ui->result) {
        int t = progress(&ui->result_anim, ui->now);
        int e = MIN(256, t * 4); /* fade in over the first quarter */
        kb_gfx_fill(g, 0, (int16_t)(sy + 16), KB_UI_W, (int16_t)(KB_UI_H - sy - 16), p->surface,
                    (uint8_t)(e * 252 / 256));
        uint32_t col;
        const struct kb_image *ic;
        const char *label;
        switch (ui->result) {
        case 1:
            col = p->sage;
            ic = &kb_icon_check_lg;
            label = c->kind == KB_AGENT_CHOICE ? "Sent" : "Allowed";
            break;
        case 2:
            col = p->danger;
            ic = &kb_icon_cross_lg;
            label = "Denied";
            break;
        case 3:
            col = p->ochre;
            ic = &kb_icon_terminal_lg;
            label = "On your computer";
            break;
        default:
            col = p->ochre;
            ic = &kb_icon_clock_lg;
            label = "Timed out";
            break;
        }
        int pop = ease_back(MIN(256, t * 3));
        int16_t cy = (int16_t)(sy + 112);
        int16_t r = (int16_t)(36 * pop / 256);
        if (r > 0) {
            kb_gfx_circle(g, 120, cy, (int16_t)(r + 10), col, (uint8_t)(e * 50 / 256));
            kb_gfx_circle(g, 120, cy, r, col, 255);
        }
        if (pop > 160) {
            kb_gfx_image(g, ic, (int16_t)(120 - ic->w / 2), (int16_t)(cy - ic->h / 2), 0xFFFAF3,
                         255);
        }
        kb_gfx_text_center(g, &kb_font_title, 120, (int16_t)(cy + 50), label, p->text,
                           (uint8_t)MIN(255, e));
        if (ui->result == 1 && c->kind == KB_AGENT_CHOICE) {
            kb_gfx_text_center(g, &kb_font_body, 120, (int16_t)(cy + 80),
                               c->options[ui->result_choice], p->muted, (uint8_t)MIN(255, e));
        } else if (ui->result >= 3) {
            kb_gfx_text_center(g, &kb_font_small, 120, (int16_t)(cy + 80),
                               "Answer it on the computer", p->muted, (uint8_t)MIN(255, e));
        }
    }
}

static void draw_toast(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    uint32_t el = ui->now - ui->toast_anim.start;
    int in = ease_out((int)MIN(256u, el * 256u / 320u));
    int out = el + 320u > TOAST_MS ? ease_out((int)MIN(256u, (el + 320u - TOAST_MS) * 256u / 320u))
                                   : 0;
    int16_t y = (int16_t)(lerp(-76, 8, in) - lerp(0, 84, out));
    const struct kb_agent_card *c = &ui->toast;

    kb_gfx_shadow(g, 10, y, 220, 62, 16, 6, 0x000000, 50);
    kb_gfx_round_rect(g, 10, y, 220, 62, 16, p->surface, 255);
    kb_gfx_round_outline(g, 10, y, 220, 62, 16, 1, p->border, 255);
    draw_badge(g, p, c->source, 36, (int16_t)(y + 31), 15, 255);
    kb_gfx_text_fit(g, &kb_font_body_bold, 60, (int16_t)(y + 9), c->title, 160, p->text, 255);
    const char *sub = c->body[0] ? c->body : kb_agent_source_name(c->source);
    kb_gfx_text_fit(g, &kb_font_small, 60, (int16_t)(y + 32), sub, 160, p->muted, 255);
}

static void draw_splash(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    int t = progress(&ui->splash, ui->now);
    kb_gfx_vgradient(g, 0, 0, KB_UI_W, KB_UI_H, p->bg, kb_gfx_mix(p->bg, p->ochre_soft, 160), 255);
    int fade_in = MIN(256, t * 5);
    int fade_out = t > 210 ? (t - 210) * 256 / 46 : 0;
    uint8_t a = (uint8_t)CLAMP(fade_in - fade_out, 0, 255);
    int pop = ease_back(MIN(256, t * 4));
    int16_t ly = (int16_t)(78 + (256 - MIN(pop, 256)) * 20 / 256);
    kb_gfx_image(g, &kb_icon_logo_64, 88, ly, 0, a);
    kb_gfx_text_center(g, &kb_font_big, 120, 152, "Doghouse", p->text, a);
    uint8_t a2 = (uint8_t)CLAMP(MIN(256, MAX(0, t - 50) * 5) - fade_out, 0, 255);
    kb_gfx_text_center(g, &kb_font_body, 120, 194, "B O A R D S", p->accent, a2);
    /* A dachshund trots across the rug. */
    kb_gfx_round_rect(g, 0, 262, KB_UI_W, 4, 2, p->rug, a2);
    int16_t dx = (int16_t)(-70 + t * 330 / 256);
    int16_t hop = (int16_t)(((ui->now / 90u) % 2u) ? 0 : 1);
    kb_gfx_image(g, &kb_icon_dog_64, dx, (int16_t)(229 - hop), 0, a2);
}

void kb_ui_draw(const struct kb_ui *ui, struct kb_gfx *g)
{
    const struct palette *p = pal(ui);
    kb_gfx_clear(g, p->bg);

    if (anim_running(&ui->splash, ui->now)) {
        draw_splash(ui, g, p);
        return;
    }

    /* Pages, sliding sideways on a tab change */
    kb_gfx_set_clip(g, 0, CONTENT_Y, KB_UI_W, TAB_Y - CONTENT_Y);
    int t = progress(&ui->page_anim, ui->now);
    if (t < 256) {
        int e = ease_out(t);
        int off = (256 - e) * KB_UI_W / 256 * ui->page_dir;
        draw_page(ui, g, p, ui->prev_page, off - KB_UI_W * ui->page_dir);
        draw_page(ui, g, p, ui->page, off);
    } else {
        draw_page(ui, g, p, ui->page, 0);
    }
    kb_gfx_reset_clip(g);

    draw_status_bar(ui, g, p);
    draw_tab_bar(ui, g, p);

    if (ui->card_open) {
        draw_card(ui, g, p);
    }
    if (ui->toast_open) {
        draw_toast(ui, g, p);
    }
}

/* ---- Input ---- */

static void knob_focus(struct kb_ui *ui, uint32_t now)
{
    ui->knob_until = now + KNOB_FOCUS_MS;
    ui->dirty = true;
}

static uint8_t row_count(uint8_t page)
{
    switch (page) {
    case KB_UI_LIGHTS: return 4;
    case KB_UI_SETTINGS: return KB_UI_SET_COUNT;
    case KB_UI_INBOX: return 5;
    default: return 0;
    }
}

static void step_setting(struct kb_ui *ui, uint8_t row, int dir)
{
    struct kb_ui_settings *s = &ui->set;
    switch (row) {
    case KB_UI_SET_DEBOUNCE:
        s->debounce_ms = (uint8_t)CLAMP(s->debounce_ms + dir, 1, 30);
        ui->changes |= KB_UI_CHANGED_SETTINGS;
        break;
    case KB_UI_SET_TAPPING:
        s->tapping_term_ms = (uint16_t)CLAMP(s->tapping_term_ms + dir * 10, 100, 500);
        ui->changes |= KB_UI_CHANGED_SETTINGS;
        break;
    case KB_UI_SET_NKRO:
        s->nkro = !s->nkro;
        ui->changes |= KB_UI_CHANGED_SETTINGS;
        break;
    case KB_UI_SET_SLEEP: {
        int idx = 0;
        for (int i = 0; i < (int)sizeof(sleep_steps); i++) {
            if (sleep_steps[i] == s->sleep_min) {
                idx = i;
            }
        }
        idx = CLAMP(idx + dir, 0, (int)sizeof(sleep_steps) - 1);
        s->sleep_min = sleep_steps[idx];
        ui->changes |= KB_UI_CHANGED_SETTINGS;
        break;
    }
    case KB_UI_SET_SCREEN:
        s->screen_pct = (uint8_t)CLAMP(s->screen_pct + dir * 10, 10, 100);
        ui->changes |= KB_UI_CHANGED_SCREEN;
        break;
    case KB_UI_SET_THEME:
        s->theme = s->theme ? KB_UI_THEME_CREAM : KB_UI_THEME_DEN;
        ui->changes |= KB_UI_CHANGED_SCREEN;
        break;
    case KB_UI_SET_AGENT:
        s->agent_cards = !s->agent_cards;
        if (ui->agent) {
            kb_agent_set_enabled(ui->agent, s->agent_cards);
        }
        ui->changes |= KB_UI_CHANGED_AGENT;
        break;
    default: break;
    }
    ui->dirty = true;
}

static void step_light(struct kb_ui *ui, uint8_t row, int dir)
{
    struct kb_ui_settings *s = &ui->set;
    switch (row) {
    case 0:
        s->effect = (uint8_t)((s->effect + KB_UI_EFFECT_COUNT + dir) % KB_UI_EFFECT_COUNT);
        break;
    case 1: s->brightness = (uint8_t)CLAMP(s->brightness + dir * 5, 0, 100); break;
    case 2: s->speed = (uint8_t)CLAMP(s->speed + dir * 5, 0, 100); break;
    default: s->hue = (uint8_t)((s->hue + KB_UI_HUE_COUNT + dir) % KB_UI_HUE_COUNT); break;
    }
    ui->changes |= KB_UI_CHANGED_LIGHTS;
    ui->dirty = true;
}

void kb_ui_knob(struct kb_ui *ui, int8_t steps, uint32_t now_ms)
{
    ui->now = now_ms;
    if (steps == 0) {
        return;
    }
    int dir = steps > 0 ? 1 : -1;
    if (ui->card_open && !ui->result) {
        int n = ui->card.option_count;
        if (n > 0) {
            ui->card_sel = (uint8_t)((ui->card_sel + n + dir) % n);
        }
        ui->dirty = true;
        return;
    }
    knob_focus(ui, now_ms);
    uint8_t page = ui->page;
    uint8_t rows = row_count(page);
    if (rows == 0) {
        kb_ui_show_page(ui, (uint8_t)((page + KB_UI_PAGE_COUNT + dir) % KB_UI_PAGE_COUNT), now_ms);
        return;
    }
    if (ui->editing) {
        for (int i = 0; i < (steps > 0 ? steps : -steps); i++) {
            if (page == KB_UI_LIGHTS) {
                step_light(ui, ui->focus[page], dir);
            } else if (page == KB_UI_SETTINGS) {
                step_setting(ui, ui->focus[page], dir);
            }
        }
        return;
    }
    int f = ui->focus[page] + dir;
    if (f < 0 || f >= rows) {
        /* Past the first or last row: on to the next tab. */
        kb_ui_show_page(ui, (uint8_t)((page + KB_UI_PAGE_COUNT + dir) % KB_UI_PAGE_COUNT), now_ms);
        ui->focus[ui->page] = (uint8_t)(dir > 0 ? 0 : MAX(0, row_count(ui->page) - 1));
        return;
    }
    ui->focus[page] = (uint8_t)f;
    ui->dirty = true;
}

void kb_ui_key(struct kb_ui *ui, uint8_t key, uint32_t now_ms)
{
    ui->now = now_ms;
    if (ui->card_open && !ui->result) {
        switch (key) {
        case KB_UI_KEY_OK: answer(ui, ui->card_sel); break;
        case KB_UI_KEY_BACK:
            if (ui->card.kind == KB_AGENT_APPROVE && ui->card.option_count > 1) {
                answer(ui, (uint8_t)(ui->card.option_count - 1));
            } else {
                send_back(ui);
            }
            break;
        case KB_UI_KEY_NEXT: kb_ui_knob(ui, 1, now_ms); break;
        case KB_UI_KEY_PREV: kb_ui_knob(ui, -1, now_ms); break;
        default: break;
        }
        return;
    }
    bool focused = kb_ui_wants_knob(ui, now_ms);
    switch (key) {
    case KB_UI_KEY_OK:
        if (!focused) {
            knob_focus(ui, now_ms);
        } else if (ui->page == KB_UI_SETTINGS && setting_is_toggle(ui->focus[ui->page])) {
            step_setting(ui, ui->focus[ui->page], 1);
            knob_focus(ui, now_ms);
        } else if (ui->page == KB_UI_LIGHTS || ui->page == KB_UI_SETTINGS) {
            ui->editing = !ui->editing;
            knob_focus(ui, now_ms);
        }
        break;
    case KB_UI_KEY_BACK:
        if (ui->editing) {
            ui->editing = false;
        } else {
            ui->knob_until = now_ms;
        }
        ui->dirty = true;
        break;
    case KB_UI_KEY_NEXT:
    case KB_UI_KEY_PREV: {
        int dir = key == KB_UI_KEY_NEXT ? 1 : -1;
        kb_ui_show_page(ui, (uint8_t)((ui->page + KB_UI_PAGE_COUNT + dir) % KB_UI_PAGE_COUNT),
                        now_ms);
        break;
    }
    default: break;
    }
}

static bool inside(int16_t x, int16_t y, int16_t rx, int16_t ry, int16_t rw, int16_t rh)
{
    return x >= rx && y >= ry && x < rx + rw && y < ry + rh;
}

static int16_t hit_test(const struct kb_ui *ui, int16_t x, int16_t y)
{
    if (ui->card_open) {
        if (ui->result || ui->closing) {
            return HIT(HIT_NONE, 0);
        }
        struct card_layout L;
        card_layout(ui, &L, sheet_y_now(ui));
        for (uint8_t i = 0; i < ui->card.option_count; i++) {
            if (inside(x, y, L.opt_x[i], (int16_t)(L.opt_y[i] - 3), L.opt_w[i],
                       (int16_t)(L.opt_h + 6))) {
                return HIT(HIT_CARD_OPT, i);
            }
        }
        if (L.body_h && inside(x, y, 14, L.body_y, 212, L.body_h)) {
            return HIT(HIT_CARD_BODY, 0);
        }
        return HIT(HIT_NONE, 0);
    }
    if (ui->toast_open && inside(x, y, 10, 8, 220, 62)) {
        return HIT(HIT_TOAST, 0);
    }
    if (y >= TAB_Y) {
        return HIT(HIT_TAB, MIN(3, x / 60));
    }
    int16_t cy = CONTENT_Y;
    switch (ui->page) {
    case KB_UI_LIGHTS:
        if (inside(x, y, 12, (int16_t)(cy + 104), 70, 36)) {
            return HIT(HIT_EFFECT_PREV, 0);
        }
        if (inside(x, y, 158, (int16_t)(cy + 104), 70, 36)) {
            return HIT(HIT_EFFECT_NEXT, 0);
        }
        for (int i = 0; i < 2; i++) {
            if (inside(x, y, 8, (int16_t)(cy + 160 + i * 38), 224, 26)) {
                return HIT(HIT_SLIDER, i);
            }
        }
        for (int i = 0; i < KB_UI_HUE_COUNT; i++) {
            if (inside(x, y, (int16_t)(12 + i * 36), (int16_t)(cy + 212), 36, 32)) {
                return HIT(HIT_HUE, i);
            }
        }
        break;
    case KB_UI_SETTINGS:
        for (int i = 0; i < KB_UI_SET_COUNT; i++) {
            int16_t ry = (int16_t)(cy + 36 + i * 29);
            if (inside(x, y, 0, ry, KB_UI_W, 29)) {
                bool editing_row = ui->editing && ui->focus[KB_UI_SETTINGS] == i &&
                                   kb_ui_wants_knob(ui, ui->now);
                if (editing_row && x >= 200) {
                    return HIT(HIT_SETTING_INC, i);
                }
                if (editing_row && x >= 120) {
                    return HIT(HIT_SETTING_DEC, i);
                }
                return HIT(HIT_SETTING, i);
            }
        }
        break;
    case KB_UI_INBOX:
        for (int i = 0; i < 5; i++) {
            if (inside(x, y, 8, (int16_t)(cy + 36 + i * 46), 224, 42)) {
                return HIT(HIT_INBOX_ROW, i);
            }
        }
        break;
    default: break;
    }
    return HIT(HIT_NONE, 0);
}

static void slider_set(struct kb_ui *ui, int idx, int16_t x)
{
    int v = CLAMP((x - 22) * 100 / 196, 0, 100);
    if (idx == 0) {
        ui->set.brightness = (uint8_t)v;
    } else {
        ui->set.speed = (uint8_t)v;
    }
    ui->changes |= KB_UI_CHANGED_LIGHTS;
    ui->dirty = true;
}

static void tap(struct kb_ui *ui, int16_t target, uint32_t now)
{
    int kind = HIT_KIND(target), i = HIT_INDEX(target);
    switch (kind) {
    case HIT_TAB: kb_ui_show_page(ui, (uint8_t)i, now); break;
    case HIT_CARD_OPT:
        ui->card_sel = (uint8_t)i;
        answer(ui, (uint8_t)i);
        break;
    case HIT_EFFECT_PREV: step_light(ui, 0, -1); ui->focus[KB_UI_LIGHTS] = 0; break;
    case HIT_EFFECT_NEXT: step_light(ui, 0, 1); ui->focus[KB_UI_LIGHTS] = 0; break;
    case HIT_HUE:
        ui->set.hue = (uint8_t)i;
        ui->focus[KB_UI_LIGHTS] = 3;
        ui->changes |= KB_UI_CHANGED_LIGHTS;
        ui->dirty = true;
        break;
    case HIT_SETTING:
        if (setting_is_toggle((uint8_t)i)) {
            step_setting(ui, (uint8_t)i, 1);
            ui->focus[KB_UI_SETTINGS] = (uint8_t)i;
        } else {
            bool same = ui->focus[KB_UI_SETTINGS] == i && ui->editing;
            ui->focus[KB_UI_SETTINGS] = (uint8_t)i;
            ui->editing = !same;
            if (i == KB_UI_SET_THEME && !same) {
                step_setting(ui, (uint8_t)i, 1);
            }
        }
        knob_focus(ui, now);
        break;
    case HIT_SETTING_DEC: step_setting(ui, (uint8_t)i, -1); knob_focus(ui, now); break;
    case HIT_SETTING_INC: step_setting(ui, (uint8_t)i, 1); knob_focus(ui, now); break;
    case HIT_TOAST:
        ui->toast_open = false;
        kb_ui_show_page(ui, KB_UI_INBOX, now);
        break;
    case HIT_INBOX_ROW: ui->focus[KB_UI_INBOX] = (uint8_t)i; ui->dirty = true; break;
    default: break;
    }
}

void kb_ui_touch(struct kb_ui *ui, bool down, int16_t x, int16_t y, uint32_t now_ms)
{
    ui->now = now_ms;
    x = (int16_t)CLAMP(x, 0, KB_UI_W - 1);
    y = (int16_t)CLAMP(y, 0, KB_UI_H - 1);

    if (down && !ui->touching) {
        ui->touching = true;
        ui->touch_x0 = ui->touch_x = x;
        ui->touch_y0 = ui->touch_y = y;
        ui->touch_t0 = now_ms;
        ui->press_target = hit_test(ui, x, y);
        anim_start(&ui->press_anim, now_ms, 120);
        if (HIT_KIND(ui->press_target) == HIT_SLIDER) {
            slider_set(ui, HIT_INDEX(ui->press_target), x);
            ui->focus[KB_UI_LIGHTS] = (uint8_t)(1 + HIT_INDEX(ui->press_target));
        }
        ui->dirty = true;
        return;
    }
    if (down) {
        int16_t dy = (int16_t)(y - ui->touch_y);
        if (HIT_KIND(ui->press_target) == HIT_SLIDER) {
            slider_set(ui, HIT_INDEX(ui->press_target), x);
        } else if (HIT_KIND(ui->press_target) == HIT_CARD_BODY) {
            struct card_layout L;
            card_layout(ui, &L, sheet_y_now(ui));
            if (dy <= -L.line_h || dy >= L.line_h) {
                int total = kb_gfx_wrap_count(body_font(&ui->card), ui->card.body,
                                              body_width(&ui->card));
                int sc = ui->card_scroll + (dy < 0 ? 1 : -1);
                ui->card_scroll = (int16_t)CLAMP(sc, 0, MAX(0, total - L.body_lines));
                ui->touch_y = y;
                ui->dirty = true;
            }
        }
        ui->touch_x = x;
        return;
    }
    if (!ui->touching) {
        return;
    }
    ui->touching = false;
    int16_t mdx = (int16_t)(x - ui->touch_x0), mdy = (int16_t)(y - ui->touch_y0);
    int16_t target = ui->press_target;
    ui->press_target = -1;
    ui->dirty = true;
    if (!ui->card_open && (mdx > 50 || mdx < -50) && (mdy < 40 && mdy > -40) &&
        HIT_KIND(target) != HIT_SLIDER) {
        int dir = mdx < 0 ? 1 : -1;
        kb_ui_show_page(ui, (uint8_t)((ui->page + KB_UI_PAGE_COUNT + dir) % KB_UI_PAGE_COUNT),
                        now_ms);
        return;
    }
    if (mdx > 12 || mdx < -12 || mdy > 12 || mdy < -12) {
        return; /* a drag, not a tap */
    }
    if (hit_test(ui, x, y) == target) {
        tap(ui, target, now_ms);
    }
}
