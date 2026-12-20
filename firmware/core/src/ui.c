/*
 * The Doghouse screen UI. Design notes (grid, type scale, colour tokens,
 * components and motion) are in firmware/core/sim/DESIGN.md; the numbers
 * here follow it.
 */
#include "kb/ui.h"

#include <stdio.h>
#include <string.h>

#include "kb/screen.h"
#include "kb/ui_assets.h"

#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define CLAMP(v, lo, hi) ((v) < (lo) ? (lo) : ((v) > (hi) ? (hi) : (v)))

/* Layout: a 4 px grid, 12 px side margins, 216 px content width. */
#define M          12
#define CW         (KB_UI_W - 2 * M)
#define STRIP_H    24
#define TITLE_Y    26
#define CONTENT_Y  60
#define TAB_Y      262
#define TAB_H      (KB_UI_H - TAB_Y)
#define BTN_H      52 /* buttons on cards */
#define ROW_H      44 /* list rows */
#define HEAD_H     30 /* list section headers */
#define STEP_H     52 /* the stepper under a row being edited */

/* Motion (ms) */
#define PAGE_MS       240u
#define CARD_IN_MS    300u
#define CARD_OUT_MS   200u
#define STAGGER_MS    45u
#define FOCUS_MS      140u
#define EDIT_MS       180u
#define PRESS_MS      100u
#define RESULT_MS     1250u
#define HOLD_MS       800u
#define ARM_MS        3000u
#define TOAST_MS      4200u
#define TOAST_IN_MS   260u
#define TOAST_OUT_MS  200u
#define KNOB_FOCUS_MS 8000u
#define WPM_SAMPLE_MS 2000u
#define DOG_IDLE_MS   5000u
#define SPRING_MS     320u  /* the paw springs back to the middle */
#define NUDGE_MS      700u  /* a tap on the track wiggles the paw */
#define DONE_MS       160u
#define DETAILS_MS    240u  /* the details slide in over the card */
#define LIFT_GO       70    /* swipe the card up this far to put it off */
#define LIFT_MS       260u

/* The left-to-right slide track on risky approvals */
#define TRACK_H     56
#define THUMB_R     24
#define SWIPE_LEFT  (M + 4 + THUMB_R)              /* resting thumb x center (40) */
#define SWIPE_MAX   (CW - 8 - 2 * THUMB_R)         /* full left-to-right travel (160 px) */
#define SWIPE_END   (SWIPE_MAX - 8)                /* risky: hold past here (152 px) */
#define SWIPE_PEEK  28                             /* the knob's pick leans this far right */

/* Hit targets: kind << 8 | index */
enum {
    HIT_NONE = 0,
    HIT_TAB,
    HIT_CARD_OPT,
    HIT_CARD_BODY,
    HIT_CARD_DEFER,
    HIT_EFFECT_PREV,
    HIT_EFFECT_NEXT,
    HIT_LIGHTS_POWER,
    HIT_SLIDER,
    HIT_HUE,
    HIT_SETTING,
    HIT_SETTING_DEC,
    HIT_SETTING_INC,
    HIT_THEME_CREAM,
    HIT_THEME_DEN,
    HIT_TOAST,
    HIT_INBOX_ROW,
    HIT_HOME_LIGHTS,
    HIT_HOME_DOG,
    HIT_DOG_BACK,
    HIT_DOG_SHUFFLE,
    HIT_DOG_COAT,
    HIT_DOG_PREV,
    HIT_DOG_NEXT,
    HIT_DOG_ACCENT,
    HIT_SWIPE,
    HIT_DETAILS_BACK,
};
#define HIT(kind, i) ((int16_t)(((kind) << 8) | (i)))
#define HIT_KIND(h)  ((h) >> 8)
#define HIT_INDEX(h) ((h) & 0xFF)

/* Colour tokens. Text pairs are checked for WCAG AA (4.5:1) at 14-17 px. */
struct palette {
    uint32_t bg, surface, surface2, surface3, border;
    uint32_t text, muted, faint;
    uint32_t accent, on_accent, accent_soft;
    uint32_t ochre, ochre_text, ochre_soft;
    uint32_t sage, sage_soft, danger, danger_soft;
    uint32_t on_fill; /* text and icons on sage, danger and agent fills */
    uint32_t rug, scrim, shadow;
};

static const struct palette cream = {
    .bg = 0xF3EADC, .surface = 0xFBF6EE, .surface2 = 0xEFE3D1, .surface3 = 0xE6D5BD,
    .border = 0xD9C6AB, .text = 0x3A2A1F, .muted = 0x6B5544, .faint = 0x735D4B,
    .accent = 0xA84A26, .on_accent = 0xFFFAF3, .accent_soft = 0xF2D8C6,
    .ochre = 0xC4922F, .ochre_text = 0x8A6414, .ochre_soft = 0xF3E2BB,
    .sage = 0x56693F, .sage_soft = 0xDFE5CF, .danger = 0xA23A29, .danger_soft = 0xF6DDD5,
    .on_fill = 0xFFFAF3, .rug = 0xE8CF9F, .scrim = 0x2A1F19, .shadow = 0x3A2A1F,
};

static const struct palette den = {
    .bg = 0x1C1511, .surface = 0x261D17, .surface2 = 0x30251D, .surface3 = 0x3B2E24,
    .border = 0x47382C, .text = 0xF2E6D6, .muted = 0xC0AA94, .faint = 0xA38D7A,
    .accent = 0xD9774B, .on_accent = 0x1C1511, .accent_soft = 0x4A2C1E,
    .ochre = 0xD8AD54, .ochre_text = 0xD8AD54, .ochre_soft = 0x4A3A1C,
    .sage = 0x9CB27A, .sage_soft = 0x2F3A22, .danger = 0xE0715C, .danger_soft = 0x4A221B,
    .on_fill = 0x1C1511, .rug = 0x4A3A2B, .scrim = 0x000000, .shadow = 0x000000,
};

/* The terminal box looks the same in both themes. */
#define TERM_BG     0x221914
#define TERM_INK    0xF2E6D6
#define TERM_ADD    0x9CCB7A
#define TERM_DEL    0xF08A78
#define TERM_PROMPT 0xD9774B
#define TERM_DIM    0xA38D7A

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
    "Debounce", "Tapping term", "N-key rollover", "Sleep after", "Screen dim", "Theme",
    "AI cards", "My dog",
};

/* Settings are listed in enum order, in four sections. */
static const char *section_before(uint8_t row)
{
    switch (row) {
    case KB_UI_SET_DEBOUNCE: return "TYPING";
    case KB_UI_SET_SLEEP: return "DISPLAY";
    case KB_UI_SET_AGENT: return "AI TOOLS";
    case KB_UI_SET_DOG: return "MASCOT";
    default: return NULL;
    }
}

static bool setting_is_toggle(uint8_t row)
{
    return row == KB_UI_SET_NKRO || row == KB_UI_SET_AGENT;
}

static bool setting_is_stepper(uint8_t row)
{
    return !setting_is_toggle(row) && row != KB_UI_SET_THEME && row != KB_UI_SET_DOG;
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
    case KB_UI_SET_DOG: snprintf(buf, size, "%s", kb_ui_dog_coat_name(s->dog_coat)); break;
    default: snprintf(buf, size, "?"); break;
    }
}

/* ---- Mascot palette & labels ---- */

struct dog_coat_pal {
    const char *name;
    uint32_t coat, shade, tan;
};

static const struct dog_coat_pal dog_coats[KB_UI_DOG_COAT_COUNT] = {
    {"Chestnut", 0xC27A4Au, 0x8E5432u, 0xE3B585u},
    {"Black & Tan", 0x3B2A22u, 0x22160Fu, 0xC98E54u},
    {"Chocolate", 0x7A4930u, 0x54301Eu, 0xC59162u},
    {"Cream", 0xEBD2AAu, 0xCBAC7Eu, 0xF7EBD6u},
    {"Red", 0xB44C2Du, 0x82341Du, 0xDFA274u},
    {"Silver", 0x8D949Du, 0x626972u, 0xD2CEC6u},
};

static const char *const dog_patterns[KB_UI_DOG_PATTERN_COUNT] = {
    "Solid", "Tan Points", "Dapple", "Piebald", "Tuxedo",
};
static const char *const dog_necks[KB_UI_DOG_NECK_COUNT] = {
    "None", "Collar", "Bandana", "Bowtie",
};
static const char *const dog_heads[KB_UI_DOG_HEAD_COUNT] = {
    "None", "Glasses", "Goggles", "Crown",
};

const char *kb_ui_dog_coat_name(uint8_t coat)
{
    return dog_coats[coat % KB_UI_DOG_COAT_COUNT].name;
}

const char *kb_ui_dog_pattern_name(uint8_t pattern)
{
    return dog_patterns[pattern % KB_UI_DOG_PATTERN_COUNT];
}

const char *kb_ui_dog_neck_name(uint8_t neck)
{
    return dog_necks[neck % KB_UI_DOG_NECK_COUNT];
}

const char *kb_ui_dog_head_name(uint8_t head)
{
    return dog_heads[head % KB_UI_DOG_HEAD_COUNT];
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

/* Ease-in cubic, 0-256 (exits). */
static int ease_in(int t)
{
    return (t * t / 256) * t / 256;
}

/* Ease-out with overshoot (back, c1 = 1.70158), 0-~280. */
static int ease_back(int t)
{
    long u = t - 256;
    long v = 256 + 691L * u * u / 256 * u / 256 / 256 + 436L * u * u / 256 / 256;
    return (int)v;
}

static int lerp(int a, int b, int t)
{
    return a + (b - a) * t / 256;
}

/* A slow 0-255-0 pulse with the given period. */
static int pulse(uint32_t now, uint32_t period)
{
    int ph = (int)((now % period) * 512u / period);
    return ph < 256 ? ph : 511 - ph;
}

/* ---- Agent bookkeeping ---- */

static uint32_t source_colour(const struct palette *p, uint8_t source)
{
    switch (source) {
    case KB_AGENT_SRC_CLAUDE: return 0xC4643A;
    case KB_AGENT_SRC_CODEX: return p == &den ? 0x8C7A6A : 0x3A2A1F;
    case KB_AGENT_SRC_ANTIGRAVITY: return p == &den ? 0x7F9A5C : 0x56693F;
    default: return p->ochre;
    }
}

/* Each agent's dachshund: 40 px on cards, 30 px in lists and toasts. */
static const struct kb_image *source_avatar(uint8_t source, bool big)
{
    switch (source) {
    case KB_AGENT_SRC_CLAUDE: return big ? &kb_icon_av_claude_40 : &kb_icon_av_claude_30;
    case KB_AGENT_SRC_CODEX: return big ? &kb_icon_av_codex_40 : &kb_icon_av_codex_30;
    case KB_AGENT_SRC_ANTIGRAVITY:
        return big ? &kb_icon_av_antigravity_40 : &kb_icon_av_antigravity_30;
    default: return big ? &kb_icon_av_other_40 : &kb_icon_av_other_30;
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
    ui->holding = false;
    anim_start(&ui->result_anim, ui->now, RESULT_MS);
    ui->dirty = true;
}

/* An approval's deny option is its last one, when it has more than one. */
static bool option_is_deny(const struct kb_agent_card *c, uint8_t i)
{
    return c->kind == KB_AGENT_APPROVE && c->option_count > 1 && i == c->option_count - 1;
}

/* On a risky approval every option but Deny needs a hold or a second press. */
static bool option_needs_confirm(const struct kb_agent_card *c, uint8_t i)
{
    return c->kind == KB_AGENT_APPROVE && (c->flags & KB_AGENT_FLAG_DANGER) &&
           !option_is_deny(c, i);
}

/*
 * The options in the order the knob visits them: reading order on screen.
 * Approvals keep Deny | Allow on the bottom row on every card, with any
 * extra options (Always allow) as full-width rows above them.
 */
static int card_order(const struct kb_agent_card *c, uint8_t order[KB_AGENT_MAX_OPTIONS])
{
    int n = MIN(c->option_count, KB_AGENT_MAX_OPTIONS);
    if (c->kind == KB_AGENT_APPROVE && n >= 2) {
        int k = 0;
        for (int i = 1; i < n - 1; i++) {
            order[k++] = (uint8_t)i;
        }
        order[k++] = (uint8_t)(n - 1);
        order[k++] = 0;
    } else {
        for (int i = 0; i < n; i++) {
            order[i] = (uint8_t)i;
        }
    }
    return n;
}

/* Only risky approvals use a left-to-right slide track guardrail. */
static bool has_track(const struct kb_agent_card *c)
{
    return c->kind == KB_AGENT_APPROVE && (c->flags & KB_AGENT_FLAG_DANGER) &&
           c->option_count >= 2;
}

/* Where the paw rests: at 0 (left), or leaning right when the knob picked Allow. */
static int swipe_rest(const struct kb_ui *ui, uint8_t sel)
{
    if (!ui->card_knob) {
        return 0;
    }
    return sel == 0 ? SWIPE_PEEK : 0;
}

/* The paw's offset from its left rest position now, in px. */
static int thumb_dx(const struct kb_ui *ui)
{
    if (ui->swiping) {
        return ui->swipe_dx;
    }
    int t = ease_out(progress(&ui->swipe_anim, ui->now));
    if (ui->swipe_done) {
        return lerp(ui->swipe_from, ui->swipe_dx, t);
    }
    int rest = lerp(swipe_rest(ui, ui->card_sel_prev), swipe_rest(ui, ui->card_sel),
                    ease_out(progress(&ui->sel_anim, ui->now)));
    if (anim_running(&ui->swipe_anim, ui->now)) {
        rest = lerp(ui->swipe_from, rest, ease_back(progress(&ui->swipe_anim, ui->now)));
    }
    if (anim_running(&ui->nudge_anim, ui->now)) {
        /* Two quick nudges to the right showing direction */
        int n = progress(&ui->nudge_anim, ui->now);
        int ph = n * 4 % 256;
        int tri = ph < 128 ? ph : 256 - ph;
        rest += tri * 16 * (256 - n) / (128 * 256);
    }
    return CLAMP(rest, 0, SWIPE_MAX);
}

static void answer(struct kb_ui *ui, uint8_t choice)
{
    if (!ui->card_open || ui->result || choice >= ui->card.option_count) {
        return;
    }
    if (has_track(&ui->card) && choice == 0) {
        /* The paw runs to the right end to confirm Allow. */
        ui->swipe_from = (int16_t)thumb_dx(ui);
        ui->swipe_dx = SWIPE_MAX;
        ui->swiping = false;
        ui->swipe_done = true;
        anim_start(&ui->swipe_anim, ui->now, DONE_MS);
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

/* Swiped up: the card goes back to the Inbox, still waiting, for later. */
static void ignore_card(struct kb_ui *ui)
{
    if (!ui->card_open || ui->result || ui->closing) {
        return;
    }
    if (kb_agent_snooze(ui->agent, ui->card.id, true) != 0) {
        return;
    }
    ui->ignoring = true;
    ui->lifting = false;
    ui->holding = false;
    ui->swiping = false;
    anim_start(&ui->lift_anim, ui->now, LIFT_MS);
    if (ui->page != KB_UI_INBOX) {
        ui->unread++;
    }
    ui->dirty = true;
}

static void set_details(struct kb_ui *ui, bool on)
{
    if (ui->details != on) {
        ui->details = on;
        ui->details_scroll = 0;
        anim_start(&ui->details_anim, ui->now, DETAILS_MS);
        ui->dirty = true;
    }
}

static void select_option(struct kb_ui *ui, uint8_t sel)
{
    if (sel != ui->card_sel) {
        ui->card_sel_prev = ui->card_sel;
        ui->card_sel = sel;
        anim_start(&ui->sel_anim, ui->now, FOCUS_MS);
    }
    ui->armed_until = ui->now;
    ui->dirty = true;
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
            ui->holding = false;
            anim_start(&ui->close_anim, ui->now, CARD_OUT_MS);
        } else if (c->state == KB_AGENT_STATE_EXPIRED) {
            finish_card(ui, 4, 0);
        }
    }

    /* Cards put off for later: keep their Inbox rows up to date. */
    for (int i = 0; i < KB_UI_HISTORY; i++) {
        struct kb_ui_history *h = &ui->history[i];
        if (!h->used || h->outcome != 0 || h->kind == KB_AGENT_NOTIFY ||
            (ui->card_open && h->id == ui->card.id)) {
            continue;
        }
        const struct kb_agent_card *c = kb_agent_find(a, h->id);
        if (!c) {
            h->outcome = 3; /* answered on the computer */
            ui->dirty = true;
        } else if (c->state == KB_AGENT_STATE_EXPIRED) {
            h->outcome = 4;
            ui->dirty = true;
        }
    }

    if (!ui->card_open) {
        const struct kb_agent_card *front = NULL;
        if (ui->reopen) {
            const struct kb_agent_card *c = kb_agent_find(a, ui->reopen_id);
            if (c && c->state == KB_AGENT_STATE_WAITING && !c->snoozed) {
                front = c;
            }
            ui->reopen = false;
        }
        if (!front) {
            front = kb_agent_front(a);
        }
        if (front) {
            ui->card = *front;
            ui->card_open = true;
            ui->card_sel = ui->card_sel_prev = front->selected;
            ui->sel_anim.start = ui->now;
            ui->sel_anim.dur = 1;
            ui->card_scroll = 0;
            ui->result = 0;
            ui->closing = false;
            ui->holding = false;
            ui->armed_until = ui->now;
            ui->card_knob = false;
            ui->swiping = false;
            ui->swipe_done = false;
            ui->swipe_dx = ui->swipe_from = 0;
            ui->swipe_anim.start = ui->nudge_anim.start = ui->now;
            ui->swipe_anim.dur = ui->nudge_anim.dur = 1;
            ui->toast_open = false;
            ui->details = false;
            ui->details_scroll = 0;
            ui->details_anim.start = ui->lift_anim.start = ui->now;
            ui->details_anim.dur = ui->lift_anim.dur = 1;
            ui->lifting = ui->ignoring = false;
            ui->lift_dy = ui->lift_from = 0;
            anim_start(&ui->card_anim, ui->now, CARD_IN_MS + 5 * STAGGER_MS + 200);
            if (!history_find(ui, front->id)) {
                history_add(ui, front);
            }
            ui->dirty = true;
        }
    }

    const struct kb_agent_card *n = kb_agent_newest_notify(a);
    if (n && !notify_seen(ui, n->id) && !(ui->card_open && !ui->closing)) {
        ui->seen_notify[ui->seen_next] = (uint16_t)(n->id + 1u);
        ui->seen_next =
            (uint8_t)((ui->seen_next + 1u) % (sizeof(ui->seen_notify) / sizeof(ui->seen_notify[0])));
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

/* ---- List geometry (settings and inbox scroll) ---- */

/* Height of the stepper opened under the row being edited, 0 to STEP_H. */
static int edit_open_h(const struct kb_ui *ui)
{
    if (!ui->editing || !setting_is_stepper(ui->focus[KB_UI_SETTINGS])) {
        return 0;
    }
    return STEP_H * ease_out(progress(&ui->edit_anim, ui->now)) / 256;
}

/* A settings row's top, from the top of the unscrolled list. */
static int set_row_top(const struct kb_ui *ui, uint8_t row)
{
    int y = 0;
    for (uint8_t i = 0; i <= row && i < KB_UI_SET_COUNT; i++) {
        if (section_before(i)) {
            y += HEAD_H;
        }
        if (i == row) {
            break;
        }
        y += ROW_H;
        if (ui->editing && i == ui->focus[KB_UI_SETTINGS]) {
            y += edit_open_h(ui);
        }
    }
    return y;
}

static int set_row_h(const struct kb_ui *ui, uint8_t row)
{
    return ROW_H + (ui->editing && row == ui->focus[KB_UI_SETTINGS] ? edit_open_h(ui) : 0);
}

static int list_height(const struct kb_ui *ui, uint8_t page)
{
    if (page == KB_UI_SETTINGS) {
        return set_row_top(ui, KB_UI_SET_COUNT - 1) + set_row_h(ui, KB_UI_SET_COUNT - 1) + 12;
    }
    int count = 0;
    for (int i = 0; i < KB_UI_HISTORY; i++) {
        count += ui->history[i].used;
    }
    return count * 58 + 8;
}

static int max_scroll(const struct kb_ui *ui, uint8_t page)
{
    return MAX(0, list_height(ui, page) - (TAB_Y - CONTENT_Y));
}

int16_t kb_ui_settings_row_y(const struct kb_ui *ui, uint8_t row)
{
    return (int16_t)(CONTENT_Y + set_row_top(ui, row) - ui->scroll[KB_UI_SETTINGS] + ROW_H / 2);
}

/* Scroll so a list item (top y, height h, unscrolled) is in view. */
static void scroll_into_view(struct kb_ui *ui, uint8_t page, int top, int h)
{
    int view = TAB_Y - CONTENT_Y - 16; /* keep clear of the bottom fade */
    int s = ui->scroll_to[page];
    if (top - 8 < s) {
        s = top - 8;
    } else if (top + h > s + view) {
        s = top + h - view;
    }
    ui->scroll_to[page] = (int16_t)CLAMP(s, 0, max_scroll(ui, page) + STEP_H);
}

static void focus_changed(struct kb_ui *ui, uint8_t page, uint8_t old)
{
    ui->focus_prev = old;
    anim_start(&ui->focus_anim, ui->now, FOCUS_MS);
    if (page == KB_UI_SETTINGS) {
        uint8_t r = ui->focus[page];
        int top = set_row_top(ui, r) - (section_before(r) && r == 0 ? HEAD_H : 0);
        scroll_into_view(ui, page, top, ROW_H + (ui->editing ? STEP_H : 0));
    } else if (page == KB_UI_INBOX) {
        scroll_into_view(ui, page, ui->focus[page] * 58, 52);
    }
}

static void set_focus(struct kb_ui *ui, uint8_t page, uint8_t row)
{
    uint8_t old = ui->focus[page];
    ui->focus[page] = row;
    if (old != row) {
        focus_changed(ui, page, old);
    }
}

static void set_editing(struct kb_ui *ui, bool on)
{
    if (on != ui->editing) {
        ui->editing = on;
        anim_start(&ui->edit_anim, ui->now, EDIT_MS);
        if (on && ui->page == KB_UI_SETTINGS) {
            uint8_t r = ui->focus[KB_UI_SETTINGS];
            scroll_into_view(ui, KB_UI_SETTINGS, set_row_top(ui, r), ROW_H + STEP_H);
        }
    }
    ui->dirty = true;
}

/* ---- Public API ---- */

void kb_ui_init(struct kb_ui *ui, struct kb_agent *agent, uint32_t now_ms)
{
    memset(ui, 0, sizeof(*ui));
    ui->agent = agent;
    ui->now = now_ms;
    ui->last_tick = now_ms;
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
    ui->prev_effect = 2;
    ui->set.brightness = 70;
    ui->set.speed = 40;
    ui->set.hue = 0;
    ui->set.dog_coat = 0;
    ui->set.dog_pattern = 1;
    ui->set.dog_neck = 1;
    ui->set.dog_head = 0;
    ui->set.dog_accent = 0;
    ui->dog_pos = 40u << 10;
    struct kb_ui_anim *idle[] = {&ui->splash, &ui->page_anim, &ui->focus_anim, &ui->edit_anim,
                                 &ui->sel_anim, &ui->press_anim, &ui->hold_anim, &ui->dog_anim};
    for (size_t i = 0; i < sizeof(idle) / sizeof(idle[0]); i++) {
        idle[i]->start = now_ms;
        idle[i]->dur = 1;
    }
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
    return (ui->card_open && !ui->result) || ui->dog_open ||
           (int32_t)(ui->knob_until - now_ms) > 0;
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
    anim_start(&ui->page_anim, now_ms, PAGE_MS);
    if (page == KB_UI_INBOX) {
        ui->unread = 0;
    }
    ui->dirty = true;
}

bool kb_ui_tick(struct kb_ui *ui, uint32_t now_ms)
{
    uint32_t dt = MIN(now_ms - ui->last_tick, 100u);
    ui->last_tick = now_ms;
    ui->now = now_ms;
    sync_agent(ui);

    bool animating = false;

    if (ui->result && !anim_running(&ui->result_anim, now_ms) && !ui->closing) {
        ui->closing = true;
        anim_start(&ui->close_anim, now_ms, CARD_OUT_MS);
    }
    if (ui->closing && !anim_running(&ui->close_anim, now_ms)) {
        ui->card_open = false;
        ui->closing = false;
        ui->result = 0;
        ui->dirty = true;
        sync_agent(ui); /* the next card, if any */
    }
    if (ui->ignoring && !anim_running(&ui->lift_anim, now_ms)) {
        ui->card_open = false;
        ui->ignoring = false;
        ui->lift_from = 0;
        ui->dirty = true;
        sync_agent(ui); /* the next card, if any */
    }
    if (ui->toast_open && !anim_running(&ui->toast_anim, now_ms)) {
        ui->toast_open = false;
        ui->dirty = true;
    }
    /* Hold to allow a risky request. */
    if (ui->holding && ui->card_open && !ui->result) {
        if (!anim_running(&ui->hold_anim, now_ms)) {
            ui->holding = false;
            answer(ui, ui->swiping ? 0 : ui->card_sel);
        }
        animating = true;
    }

    /* The trotting dog keeps pace with the typing. */
    if (ui->status.wpm > 0) {
        ui->dog_pos += dt * (uint32_t)(18u + ui->status.wpm / 2u) * 1024u / 1000u;
        ui->dog_idle_at = now_ms;
        animating |= ui->page == KB_UI_HOME && !ui->card_open;
    }

    /* Lists ease towards their scroll target. */
    for (int pg = KB_UI_SETTINGS; pg <= KB_UI_INBOX; pg++) {
        int target = CLAMP(ui->scroll_to[pg], 0, max_scroll(ui, (uint8_t)pg));
        ui->scroll_to[pg] = (int16_t)target;
        int cur = ui->scroll[pg];
        if (cur != target) {
            int step = (target - cur) * (int)MIN(256u, dt * 256u / 90u) / 256;
            if (step == 0) {
                step = target > cur ? 1 : -1;
            }
            ui->scroll[pg] = (int16_t)(cur + step);
            animating = true;
        }
    }

    animating |= anim_running(&ui->splash, now_ms);
    animating |= anim_running(&ui->page_anim, now_ms);
    animating |= anim_running(&ui->focus_anim, now_ms);
    animating |= anim_running(&ui->edit_anim, now_ms);
    animating |= ui->card_open; /* countdown */
    animating |= ui->toast_open;
    animating |= anim_running(&ui->press_anim, now_ms);
    animating |= anim_running(&ui->swipe_anim, now_ms) || anim_running(&ui->nudge_anim, now_ms);
    animating |= anim_running(&ui->details_anim, now_ms) || anim_running(&ui->lift_anim, now_ms);
    animating |= ui->dog_open || anim_running(&ui->dog_anim, now_ms);
    if (ui->page == KB_UI_LIGHTS && ui->set.effect != 0 && ui->set.effect != 5) {
        animating = true; /* the live preview */
    }
    if (ui->page == KB_UI_INBOX && kb_agent_pending(ui->agent)) {
        animating = true; /* the waiting dot pulses */
    }

    bool redraw = ui->dirty || animating;
    ui->dirty = false;
    return redraw;
}

/* ---- Drawing helpers ---- */

static void draw_badge(struct kb_gfx *g, const struct palette *p, uint8_t source, int16_t cx,
                       int16_t cy, int16_t r, uint8_t alpha)
{
    const struct kb_image *av = source_avatar(source, r >= 18);
    /* A thin ring keeps the dog's disc off the surface in both themes. */
    kb_gfx_circle(g, cx, cy, (int16_t)(av->w / 2 + 1), p->border, alpha);
    kb_gfx_image(g, av, (int16_t)(cx - av->w / 2), (int16_t)(cy - av->h / 2), 0, alpha);
}

/* Text with extra letter spacing (section headers, the splash). */
static int16_t text_spaced(struct kb_gfx *g, const struct kb_font *f, int16_t x, int16_t y,
                           const char *s, int sp, uint32_t rgb, uint8_t a)
{
    for (; *s; s++) {
        x = (int16_t)(kb_gfx_text(g, f, x, y, s, 1, rgb, a) + sp);
    }
    return x;
}

static int16_t spaced_width(const struct kb_font *f, const char *s, int sp)
{
    int w = 0;
    for (; *s; s++) {
        w += kb_gfx_text_width(f, s, 1) + sp;
    }
    return (int16_t)(w - sp);
}

static void text_right(struct kb_gfx *g, const struct kb_font *f, int16_t right, int16_t y,
                       const char *s, uint32_t rgb, uint8_t a)
{
    kb_gfx_text(g, f, (int16_t)(right - kb_gfx_text_width(f, s, SIZE_MAX)), y, s, SIZE_MAX, rgb, a);
}

/* Wrapped text, each line centred on cx. */
static void text_center_wrapped(struct kb_gfx *g, const struct kb_font *f, int16_t cx, int16_t y,
                                const char *s, int16_t max_w, int max_lines, uint32_t rgb,
                                uint8_t a)
{
    for (int l = 0; l < max_lines && *s; l++) {
        const char *next;
        size_t n = kb_gfx_wrap(f, s, max_w, &next);
        if (next == s) {
            break;
        }
        int16_t w = kb_gfx_text_width(f, s, n);
        kb_gfx_text(g, f, (int16_t)(cx - w / 2), (int16_t)(y + l * f->line), s, n, rgb, a);
        s = next;
    }
}

/* y of text of font f centred in a box from y to y + h. */
static int16_t text_mid(const struct kb_font *f, int16_t y, int16_t h)
{
    /* Centre the x-height band: Fredoka's caps sit low in the line. */
    return (int16_t)(y + (h - f->ascent) / 2 - f->ascent / 6);
}

static void focus_ring(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y, int16_t w,
                       int16_t h, int16_t r)
{
    kb_gfx_round_outline(g, (int16_t)(x - 4), (int16_t)(y - 4), (int16_t)(w + 8), (int16_t)(h + 8),
                         (int16_t)(r + 4), 2, p->accent, 255);
}

/* Fade a list into the background above the tab bar. */
static void bottom_fade(struct kb_gfx *g, const struct palette *p)
{
    for (int i = 0; i < 8; i++) { /* and a short one under the title */
        kb_gfx_fill(g, 0, (int16_t)(CONTENT_Y + i), KB_UI_W, 1, p->bg, (uint8_t)(255 - i * 32));
    }
    for (int i = 0; i < 18; i++) {
        kb_gfx_fill(g, 0, (int16_t)(TAB_Y - 18 + i), KB_UI_W, 1, p->bg, (uint8_t)(i * 255 / 18));
    }
}

static void draw_page_title(struct kb_gfx *g, const struct palette *p, int dx, const char *title,
                            const char *aside)
{
    kb_gfx_text(g, &kb_font_title, (int16_t)(dx + M), TITLE_Y, title, SIZE_MAX, p->text, 255);
    if (aside) {
        text_right(g, &kb_font_caption, (int16_t)(dx + KB_UI_W - M), (int16_t)(TITLE_Y + 9), aside,
                   p->faint, 255);
    }
}

/* ---- Chrome: status strip and tab bar ---- */

static const uint32_t layer_colours[4] = {0xB4532D, 0x667A4C, 0xC4922F, 0x7A5C8A};

static void draw_status_strip(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    kb_gfx_circle(g, M + 4, 12, 4, layer_colours[ui->status.layer_index & 3u], 255);
    kb_gfx_text(g, &kb_font_caption, M + 14, 3, ui->status.layer, SIZE_MAX, p->muted, 255);

    /* Wired-only keyboard: keep the status strip free of redundant transport/battery clutter. */
    int16_t x = KB_UI_W - M;
    if (ui->status.locks & KB_LOCK_CAPS) {
        x = (int16_t)(x - 24);
        kb_gfx_round_rect(g, x, 4, 22, 17, 6, p->accent, 255);
        kb_gfx_text_center(g, &kb_font_caption, (int16_t)(x + 11), 3, "A", p->on_accent, 255);
        x = (int16_t)(x - 4);
    }
    if (kb_ui_wants_knob(ui, ui->now) && !ui->card_open) {
        x = (int16_t)(x - 20);
        kb_gfx_image(g, &kb_icon_knob, x, 4, p->accent, 255);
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

    /* The pill slides to the new tab, and stretches on the way. */
    int t = ease_out(progress(&ui->page_anim, ui->now));
    int from = ui->prev_page * 60 + 6, to = ui->page * 60 + 6;
    int pill_x = lerp(from, to, t);
    int stretch = (t < 256 ? (128 - (t > 128 ? t - 128 : 128 - t)) * 16 / 128 : 0);
    kb_gfx_round_rect(g, (int16_t)(pill_x - stretch / 2), TAB_Y + 6, (int16_t)(48 + stretch), 28,
                      14, p->accent_soft, 255);

    for (int i = 0; i < KB_UI_PAGE_COUNT; i++) {
        int16_t cx = (int16_t)(i * 60 + 30);
        bool active = i == ui->page;
        kb_gfx_image(g, tab_icons[i], (int16_t)(cx - 12), TAB_Y + 8, active ? p->accent : p->faint,
                     255);
        kb_gfx_text_center(g, &kb_font_caption, cx, TAB_Y + 34, tab_names[i],
                           active ? p->text : p->faint, 255);
        if (i == KB_UI_INBOX && ui->unread) {
            char b[4];
            snprintf(b, sizeof(b), "%u", MIN(ui->unread, 9u));
            kb_gfx_circle(g, (int16_t)(cx + 13), TAB_Y + 10, 9, p->surface, 255);
            kb_gfx_circle(g, (int16_t)(cx + 13), TAB_Y + 10, 8, p->accent, 255);
            kb_gfx_text_center(g, &kb_font_caption, (int16_t)(cx + 13), TAB_Y + 2, b, p->on_accent,
                               255);
        }
    }
}

/* ---- Home ---- */

static void tile(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y, int16_t w,
                 int16_t h, const char *label, const char *value, uint32_t dot, bool tappable,
                 bool pressed)
{
    int16_t yy = (int16_t)(y + (tappable && pressed ? 2 : 0));
    if (tappable) {
        kb_gfx_shadow(g, x, yy, w, h, 14, 3, p->shadow, pressed ? 6 : 14);
        kb_gfx_round_rect(g, x, yy, w, h, 14, pressed ? p->surface2 : p->surface, 255);
    } else {
        /* Read-only status tiles stay recessed so tappable surfaces stand apart. */
        kb_gfx_round_rect(g, x, yy, w, h, 14, p->surface2, 255);
        kb_gfx_round_outline(g, x, yy, w, h, 14, 1, p->border, 255);
    }
    kb_gfx_text(g, &kb_font_caption, (int16_t)(x + 12), (int16_t)(yy + 8), label, SIZE_MAX,
                p->muted, 255);
    int16_t vx = (int16_t)(x + 12);
    if (dot) {
        kb_gfx_circle(g, (int16_t)(vx + 5), (int16_t)(yy + 41), 5, dot, 255);
        vx = (int16_t)(vx + 16);
    }
    kb_gfx_text_fit(g, &kb_font_label, vx, (int16_t)(yy + 29), value,
                    (int16_t)(w - (vx - x) - (tappable ? 26 : 8)), p->text, 255);
    if (tappable) {
        kb_gfx_image(g, &kb_icon_chev_r, (int16_t)(x + w - 24), (int16_t)(yy + 30), p->faint, 255);
    }
}

static void build_dog_palettes(const struct kb_ui *ui, uint32_t base_pal[16], uint32_t acc_pal[16])
{
    const struct dog_coat_pal *cp = &dog_coats[ui->set.dog_coat % KB_UI_DOG_COAT_COUNT];
    uint32_t coat = 0xFF000000u | cp->coat;
    uint32_t shade = 0xFF000000u | cp->shade;
    uint32_t tan = 0xFF000000u | cp->tan;
    uint32_t dark = 0xFF2A1A10u;
    uint32_t light = 0xFFFFFAF3u;
    uint32_t white = 0xFFFAF4EAu;
    uint32_t w_shade = 0xFFDCD3C6u;
    uint32_t merle_lit = 0xFF000000u | kb_gfx_mix(cp->coat, 0xECE2D6u, 155);
    uint32_t merle_shade = 0xFF000000u | kb_gfx_mix(cp->shade, 0xD6CCC0u, 145);
    uint32_t merle_dark = 0xFF000000u | kb_gfx_mix(cp->coat, cp->shade, 190);

    memset(base_pal, 0, 16 * sizeof(uint32_t));
    base_pal[1] = coat;
    base_pal[2] = shade;
    base_pal[4] = dark;
    base_pal[5] = light;

    switch (ui->set.dog_pattern % KB_UI_DOG_PATTERN_COUNT) {
    case 0: { /* Solid */
        uint32_t s_tan = 0xFF000000u | kb_gfx_mix(cp->coat, cp->tan, 35);
        base_pal[3] = s_tan;
        base_pal[6] = coat;
        base_pal[7] = coat;
        base_pal[8] = coat;
        base_pal[9] = shade;
        base_pal[10] = shade;
        base_pal[11] = coat;
        base_pal[12] = shade;
        base_pal[13] = coat;
        base_pal[14] = s_tan;
        base_pal[15] = coat;
        break;
    }
    case 2: /* Dapple (merle) */
        base_pal[3] = tan;
        base_pal[6] = merle_lit;
        base_pal[7] = coat;
        base_pal[8] = coat;
        base_pal[9] = shade;
        base_pal[10] = merle_shade;
        base_pal[11] = merle_dark;
        base_pal[12] = shade;
        base_pal[13] = merle_lit;
        base_pal[14] = tan;
        base_pal[15] = merle_lit;
        break;
    case 3: /* Piebald */
        base_pal[3] = tan;
        base_pal[6] = coat;
        base_pal[7] = white;
        base_pal[8] = white;
        base_pal[9] = w_shade;
        base_pal[10] = shade;
        base_pal[11] = coat;
        base_pal[12] = w_shade;
        base_pal[13] = white;
        base_pal[14] = white;
        base_pal[15] = white;
        break;
    case 4: /* Tuxedo */
        base_pal[3] = 0xFF000000u | kb_gfx_mix(cp->coat, cp->tan, 70);
        base_pal[6] = coat;
        base_pal[7] = white;
        base_pal[8] = coat;
        base_pal[9] = shade;
        base_pal[10] = shade;
        base_pal[11] = coat;
        base_pal[12] = w_shade;
        base_pal[13] = coat;
        base_pal[14] = white;
        base_pal[15] = white;
        break;
    default: /* Tan Points */
        base_pal[3] = tan;
        base_pal[6] = coat;
        base_pal[7] = coat;
        base_pal[8] = coat;
        base_pal[9] = shade;
        base_pal[10] = shade;
        base_pal[11] = coat;
        base_pal[12] = shade;
        base_pal[13] = coat;
        base_pal[14] = tan;
        base_pal[15] = coat;
        break;
    }

    memset(acc_pal, 0, 16 * sizeof(uint32_t));
    uint32_t acc_c = hues[ui->set.dog_accent % KB_UI_HUE_COUNT];
    uint32_t acc_full = 0xFF000000u | acc_c;
    uint32_t acc_dark = 0xFF000000u | kb_gfx_mix(acc_c, 0x000000u, 55);

    switch (ui->set.dog_neck % KB_UI_DOG_NECK_COUNT) {
    case 1: /* Collar */
        acc_pal[8] = acc_full;
        acc_pal[13] = 0xFFE8C15Au;
        acc_pal[14] = 0x581E120Au;
        break;
    case 2: /* Bandana */
        acc_pal[8] = acc_dark;
        acc_pal[11] = acc_full;
        acc_pal[12] = light;
        acc_pal[14] = 0x581E120Au;
        break;
    case 3: /* Bowtie */
        acc_pal[9] = acc_dark;
        acc_pal[10] = acc_full;
        acc_pal[14] = 0x581E120Au;
        break;
    default: break;
    }

    switch (ui->set.dog_head % KB_UI_DOG_HEAD_COUNT) {
    case 1: /* Glasses */
        acc_pal[1] = 0xFF564336u;
        acc_pal[2] = 0x70E8F4FAu;
        break;
    case 2: /* Goggles */
        acc_pal[3] = 0xFF3A2A1Fu;
        acc_pal[4] = 0xFF7DC2D4u;
        acc_pal[5] = light;
        break;
    case 3: /* Crown */
        acc_pal[6] = 0xFFEDB83Du;
        acc_pal[7] = acc_full;
        acc_pal[15] = 0x581E120Au;
        break;
    default: break;
    }
}

static void draw_custom_dog(const struct kb_ui *ui, struct kb_gfx *g, const struct kb_image *base,
                            const struct kb_image *acc, int16_t x, int16_t y, uint8_t alpha)
{
    uint32_t bp[16], ap[16];
    build_dog_palettes(ui, bp, ap);
    kb_gfx_image_pal(g, base, x, y, bp, false, alpha);
    if ((ui->set.dog_neck % KB_UI_DOG_NECK_COUNT) != 0 ||
        (ui->set.dog_head % KB_UI_DOG_HEAD_COUNT) != 0) {
        kb_gfx_image_pal(g, acc, x, y, ap, false, alpha);
    }
}

static void draw_home(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int dx)
{
    draw_page_title(g, p, dx, ui->status.board, NULL);

    /* Words per minute, and a dachshund that runs as fast as you type. */
    int16_t x = (int16_t)(dx + M), y = 62;
    kb_gfx_shadow(g, x, y, CW, 88, 16, 3, p->shadow, 14);
    kb_gfx_round_rect(g, x, y, CW, 88, 16, p->surface, 255);
    char wpm[8];
    snprintf(wpm, sizeof(wpm), "%u", ui->status.wpm);
    kb_gfx_text(g, &kb_font_display, (int16_t)(x + 14), (int16_t)(y + 8), wpm, SIZE_MAX, p->text,
                255);
    kb_gfx_text(g, &kb_font_caption, (int16_t)(x + 16), (int16_t)(y + 58), "words / min",
                SIZE_MAX, p->muted, 255);
    bool idle = ui->status.wpm == 0 && ui->now - ui->dog_idle_at > DOG_IDLE_MS;
    int16_t gx = (int16_t)(x + 128), gy = (int16_t)(y + 26);
    kb_gfx_round_rect(g, (int16_t)(x + 104), (int16_t)(y + 70), 104, 3, 1, p->rug, 255);
    if (ui->status.wpm > 0) {
        uint32_t step = ui->dog_pos >> 10;
        bool b = (step / 9u) % 2u;
        /* Speed lines stream back from the dog; more of them the faster it goes. */
        int lines = MIN(3, 1 + ui->status.wpm / 40);
        for (int i = 0; i < lines; i++) {
            int len = 10 + (int)((step * 3u + (uint32_t)i * 11u) % 12u);
            int16_t ly = (int16_t)(gy + 12 + i * 9);
            int16_t lx = (int16_t)(gx - 6 - (int)((step + (uint32_t)i * 7u) % 10u));
            kb_gfx_line(g, (lx - len) * 16, ly * 16, lx * 16, ly * 16, 2, p->faint,
                        (uint8_t)(200 - i * 40));
        }
        if (ui->status.wpm >= 65u) {
            draw_custom_dog(ui, g, b ? &kb_icon_dog_run_b : &kb_icon_dog_run_a,
                            b ? &kb_icon_dog_run_b_acc : &kb_icon_dog_run_a_acc, gx,
                            (int16_t)(gy - (b ? 3 : 0)), 255);
        } else {
            draw_custom_dog(ui, g, b ? &kb_icon_dog_trot_76_b : &kb_icon_dog_trot_76_a,
                            b ? &kb_icon_dog_trot_76_b_acc : &kb_icon_dog_trot_76_a_acc, gx,
                            (int16_t)(gy - (b ? 1 : 0)), 255);
        }
    } else if (idle) {
        draw_custom_dog(ui, g, &kb_icon_dog_sleep_44, &kb_icon_dog_sleep_44_acc,
                        (int16_t)(x + 138), (int16_t)(y + 37), 255);
        int z = pulse(ui->now, 2400);
        kb_gfx_text(g, &kb_font_caption, (int16_t)(x + 190), (int16_t)(y + 22 - z / 64), "z",
                    SIZE_MAX, p->faint, (uint8_t)(120 + z / 2));
    } else {
        draw_custom_dog(ui, g, &kb_icon_dog_sit_72, &kb_icon_dog_sit_72_acc, (int16_t)(x + 130),
                        (int16_t)(y + 24), 255);
    }

    /* Layer (recessed read-only) and Lights (raised, opens the Lights page) */
    bool pressed = ui->touching && ui->press_target == HIT(HIT_HOME_LIGHTS, 0);
    tile(g, p, x, 160, 104, 58, "Layer", ui->status.layer,
         layer_colours[ui->status.layer_index & 3u], false, false);
    tile(g, p, (int16_t)(x + 112), 160, 104, 58, "Lights", kb_ui_effect_name(ui->set.effect),
         ui->set.effect == 5 ? p->border : hues[ui->set.hue % KB_UI_HUE_COUNT], true, pressed);

    /* Lock indicators (left) and quiet Knob target chip (right); wired USB needs no rate chip. */
    int16_t cy = 228;
    int16_t cx = x;
    static const struct {
        uint8_t bit;
        const char *name;
    } locks[] = {{KB_LOCK_CAPS, "Caps"}, {KB_LOCK_NUM, "Num"}};
    for (size_t i = 0; i < 2; i++) {
        bool on = ui->status.locks & locks[i].bit;
        int16_t lw = (int16_t)(kb_gfx_text_width(&kb_font_caption, locks[i].name, SIZE_MAX) + 24);
        if (on) {
            kb_gfx_round_rect(g, cx, cy, lw, 26, 13, p->accent, 255);
        } else {
            kb_gfx_round_outline(g, cx, cy, lw, 26, 13, 1, p->border, 255);
        }
        kb_gfx_text(g, &kb_font_caption, (int16_t)(cx + 12), (int16_t)(cy + 4), locks[i].name,
                    SIZE_MAX, on ? p->on_accent : p->faint, 255);
        cx = (int16_t)(cx + lw + 6);
    }
    bool ui_knob = kb_ui_wants_knob(ui, ui->now) && !ui->card_open;
    const char *klabel = ui_knob ? "Knob: UI" : "Knob: Vol";
    int16_t kw = (int16_t)(kb_gfx_text_width(&kb_font_caption, klabel, SIZE_MAX) + 30);
    int16_t kx = (int16_t)(dx + KB_UI_W - M - kw);
    if (ui_knob) {
        kb_gfx_round_rect(g, kx, cy, kw, 26, 13, p->accent_soft, 255);
        kb_gfx_image(g, &kb_icon_knob, (int16_t)(kx + 7), (int16_t)(cy + 5), p->accent, 255);
        kb_gfx_text(g, &kb_font_caption, (int16_t)(kx + 24), (int16_t)(cy + 4), klabel, SIZE_MAX,
                    p->accent, 255);
    } else {
        kb_gfx_round_rect(g, kx, cy, kw, 26, 13, p->surface2, 255);
        kb_gfx_image(g, &kb_icon_knob, (int16_t)(kx + 7), (int16_t)(cy + 5), p->muted, 255);
        kb_gfx_text(g, &kb_font_caption, (int16_t)(kx + 24), (int16_t)(cy + 4), klabel, SIZE_MAX,
                    p->muted, 255);
    }
}

/* ---- Lights ---- */

/* The lights preview colour of key (col, row). */
static uint32_t effect_colour(const struct kb_ui *ui, int col, int row)
{
    uint32_t base = hues[ui->set.hue % KB_UI_HUE_COUNT];
    uint32_t t = ui->now * (uint32_t)(20 + ui->set.speed * 3) / 100u;
    uint32_t c = base;
    switch (ui->set.effect) {
    case 0: break;
    case 1: { /* breathe */
        int ph = (int)((t / 4u) % 512u);
        int v = ph < 256 ? ph : 511 - ph;
        c = kb_gfx_mix(0x000000, base, (uint8_t)(60 + v * 195 / 255));
        break;
    }
    case 2: { /* ember: a warm wave across */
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
        int dxk = col - 6, dyk = row - 1;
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

static void toggle(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y, bool on)
{
    kb_gfx_round_rect(g, x, y, 44, 26, 13, on ? p->sage : p->border, 255);
    kb_gfx_shadow(g, (int16_t)(on ? x + 20 : x + 2), (int16_t)(y + 2), 22, 22, 11, 2, 0x000000, 30);
    kb_gfx_circle(g, (int16_t)(on ? x + 31 : x + 13), (int16_t)(y + 13), 11, 0xFFFCF7, 255);
}

/* Lights rows: 0 effect, 1 brightness, 2 speed, 3 colour */
static struct kb_rect lights_rect(uint8_t row, int dx)
{
    switch (row) {
    case 0: return (struct kb_rect){(int16_t)(dx + M), 104, CW, 42};
    case 1: return (struct kb_rect){(int16_t)(dx + M), 154, CW, 32};
    case 2: return (struct kb_rect){(int16_t)(dx + M), 192, CW, 32};
    default: return (struct kb_rect){(int16_t)(dx + M), 228, CW, 28};
    }
}

static void slider(struct kb_gfx *g, const struct palette *p, struct kb_rect r, const char *label,
                   uint8_t value, bool editing, bool dimmed)
{
    kb_gfx_round_rect(g, r.x, r.y, r.w, r.h, r.h / 2, p->surface2, 255);
    uint32_t bar_c = kb_gfx_mix(p->surface2, p->accent, editing ? 115 : (dimmed ? 40 : 80));
    int16_t fill = (int16_t)MAX(r.h, r.w * value / 100);
    kb_gfx_round_rect(g, r.x, r.y, fill, r.h, r.h / 2, bar_c, 255);
    /* Bottom edge grip never crosses the label or percentage text. */
    int16_t gx = (int16_t)CLAMP(r.x + fill - 16, r.x + 12, r.x + r.w - 22);
    kb_gfx_round_rect(g, gx, (int16_t)(r.y + r.h - 5), 10, 3, 1, p->accent, dimmed ? 120 : 255);
    int16_t ty = text_mid(&kb_font_caption, r.y, r.h);
    uint32_t ink = dimmed ? p->muted : p->text;
    kb_gfx_text(g, &kb_font_caption, (int16_t)(r.x + 12), ty, label, SIZE_MAX, ink, 255);
    char v[8];
    snprintf(v, sizeof(v), "%u%%", value);
    text_right(g, &kb_font_caption, (int16_t)(r.x + r.w - 12), ty, v, ink, 255);
}

/* A focus highlight that slides between two rectangles. */
static struct kb_rect slide_rect(struct kb_rect a, struct kb_rect b, int t)
{
    return (struct kb_rect){(int16_t)lerp(a.x, b.x, t), (int16_t)lerp(a.y, b.y, t),
                            (int16_t)lerp(a.w, b.w, t), (int16_t)lerp(a.h, b.h, t)};
}

static void draw_lights(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int dx)
{
    bool knob = kb_ui_wants_knob(ui, ui->now) && ui->page == KB_UI_LIGHTS;
    uint8_t f = ui->focus[KB_UI_LIGHTS];
    bool lights_on = ui->set.effect != 5;
    draw_page_title(g, p, dx, "Lights", NULL);
    toggle(g, p, (int16_t)(dx + KB_UI_W - M - 44), TITLE_Y + 2, lights_on);

    /* Mini keyboard preview */
    int16_t px0 = (int16_t)(dx + M), py0 = 58;
    kb_gfx_round_rect(g, px0, py0, CW, 38, 10, 0x2A1F19, 255);
    for (int row = 0; row < 3; row++) {
        int off = row == 1 ? 4 : row == 2 ? 8 : 0;
        for (int col = 0; col < 12; col++) {
            if (row > 0 && col == 11) {
                continue;
            }
            int16_t kx = (int16_t)(px0 + 7 + off + col * 17);
            int16_t ky = (int16_t)(py0 + 5 + row * 10);
            uint32_t c = lights_on ? effect_colour(ui, col, row) : 0x3D2E25;
            kb_gfx_round_rect(g, kx, ky, 15, 8, 2, c, 255);
            if (lights_on) {
                kb_gfx_fill(g, (int16_t)(kx + 3), (int16_t)(ky + 1), 9, 2,
                            kb_gfx_mix(c, 0xFFFFFF, 60), 255);
            }
        }
    }

    /* Effect picker */
    struct kb_rect e = lights_rect(0, dx);
    kb_gfx_round_rect(g, e.x, e.y, e.w, e.h, 14, p->surface, 255);
    bool prev_p = ui->touching && ui->press_target == HIT(HIT_EFFECT_PREV, 0);
    bool next_p = ui->touching && ui->press_target == HIT(HIT_EFFECT_NEXT, 0);
    if (prev_p) {
        kb_gfx_round_rect(g, e.x, e.y, 44, e.h, 14, p->surface2, 255);
    }
    if (next_p) {
        kb_gfx_round_rect(g, (int16_t)(e.x + e.w - 44), e.y, 44, e.h, 14, p->surface2, 255);
    }
    kb_gfx_image(g, &kb_icon_chev_l, (int16_t)(e.x + 12), (int16_t)(e.y + 11), p->muted, 255);
    kb_gfx_image(g, &kb_icon_chev_r, (int16_t)(e.x + e.w - 32), (int16_t)(e.y + 11), p->muted, 255);
    kb_gfx_text_center(g, &kb_font_label, (int16_t)(e.x + e.w / 2), (int16_t)(e.y + 2),
                       kb_ui_effect_name(ui->set.effect), lights_on ? p->text : p->muted, 255);
    for (int i = 0; i < KB_UI_EFFECT_COUNT; i++) {
        bool on = i == ui->set.effect;
        int16_t ex = (int16_t)(e.x + e.w / 2 - (KB_UI_EFFECT_COUNT - 1) * 5 + i * 10);
        if (on) {
            kb_gfx_round_rect(g, (int16_t)(ex - 5), (int16_t)(e.y + 30), 10, 5, 2, p->accent, 255);
        } else {
            kb_gfx_circle(g, ex, (int16_t)(e.y + 32), 2, p->border, 255);
        }
    }

    bool editing = knob && ui->editing;
    slider(g, p, lights_rect(1, dx), "Brightness", ui->set.brightness, editing && f == 1,
           !lights_on);
    slider(g, p, lights_rect(2, dx), "Speed", ui->set.speed, editing && f == 2, !lights_on);

    /* Colour swatches */
    int16_t sy = 240;
    for (int i = 0; i < KB_UI_HUE_COUNT; i++) {
        int16_t cx = (int16_t)(dx + M + 18 + i * 36);
        bool sel = i == ui->set.hue;
        if (sel) {
            kb_gfx_circle(g, cx, sy, 16, p->text, 255);
            kb_gfx_circle(g, cx, sy, 14, p->bg, 255);
        }
        kb_gfx_circle(g, cx, sy, 12, hues[i], lights_on ? 255 : 150);
        if (sel) {
            kb_gfx_image(g, &kb_icon_check, (int16_t)(cx - 11), (int16_t)(sy - 11), 0xFFFAF3, 255);
        }
    }

    if (knob) {
        int t = ease_out(progress(&ui->focus_anim, ui->now));
        struct kb_rect r = slide_rect(lights_rect(ui->focus_prev, dx), lights_rect(f, dx), t);
        int16_t rad = (int16_t)(r.h / 2 > 14 ? 14 : r.h / 2);
        if (f == 3 && t >= 256) { /* the colour row: ring the picked swatch */
            int16_t cx = (int16_t)(dx + M + 18 + ui->set.hue * 36);
            r = (struct kb_rect){(int16_t)(cx - 15), (int16_t)(sy - 15), 30, 30};
            rad = 15;
        }
        if (editing) { /* editing: a soft glow round the ring, and arrows */
            int glow = 150 + pulse(ui->now, 1200) * 105 / 255;
            kb_gfx_round_outline(g, (int16_t)(r.x - 7), (int16_t)(r.y - 7), (int16_t)(r.w + 14),
                                 (int16_t)(r.h + 14), (int16_t)(rad + 7), 4, p->accent,
                                 (uint8_t)(glow * 70 / 255));
        }
        focus_ring(g, p, r.x, r.y, r.w, r.h, rad);
    }
}

/* ---- Settings ---- */

static void segmented(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int16_t x,
                      int16_t y)
{
    kb_gfx_round_rect(g, x, y, 112, 30, 10, p->surface2, 255);
    int16_t sx = (int16_t)(x + 2 + (ui->set.theme ? 54 : 0));
    kb_gfx_shadow(g, sx, (int16_t)(y + 2), 54, 26, 8, 2, p->shadow, 20);
    kb_gfx_round_rect(g, sx, (int16_t)(y + 2), 54, 26, 8, p->surface, 255);
    static const char *const names[2] = {"Cream", "Den"};
    for (int i = 0; i < 2; i++) {
        bool on = (int)ui->set.theme == i;
        kb_gfx_text_center(g, on ? &kb_font_label : &kb_font_body, (int16_t)(x + 29 + i * 54),
                           (int16_t)(y + 3), names[i], on ? p->text : p->faint, 255);
    }
}

static void square_button(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y,
                          int16_t w, int16_t h, const struct kb_image *ic, bool pressed)
{
    int16_t yy = (int16_t)(y + (pressed ? 2 : 0));
    kb_gfx_round_rect(g, x, yy, w, h, 12, pressed ? p->surface3 : p->surface2, 255);
    kb_gfx_round_outline(g, x, yy, w, h, 12, 1, p->border, 255);
    kb_gfx_image(g, ic, (int16_t)(x + (w - ic->w) / 2), (int16_t)(yy + (h - ic->h) / 2), p->text,
                 255);
}

static void draw_settings(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int dx)
{
    bool knob = kb_ui_wants_knob(ui, ui->now) && ui->page == KB_UI_SETTINGS;
    uint8_t f = ui->focus[KB_UI_SETTINGS];
    int top = CONTENT_Y - ui->scroll[KB_UI_SETTINGS];
    struct kb_rect old_clip = g->clip;
    kb_gfx_set_clip(g, (int16_t)MAX(old_clip.x, 0), CONTENT_Y, KB_UI_W, TAB_Y - CONTENT_Y);

    /* The knob's highlight slides between rows. */
    if (knob) {
        int t = ease_out(progress(&ui->focus_anim, ui->now));
        int ya = top + set_row_top(ui, ui->focus_prev), yb = top + set_row_top(ui, f);
        int16_t hy = (int16_t)lerp(ya, yb, t);
        int16_t hh = (int16_t)set_row_h(ui, f);
        kb_gfx_round_rect(g, (int16_t)(dx + 6), hy, KB_UI_W - 12, hh, 12,
                          ui->editing ? p->accent_soft : p->surface, 255);
        kb_gfx_round_outline(g, (int16_t)(dx + 6), hy, KB_UI_W - 12, hh, 12, 2, p->accent, 255);
    }

    for (uint8_t i = 0; i < KB_UI_SET_COUNT; i++) {
        const char *sec = section_before(i);
        int ry = top + set_row_top(ui, i);
        if (sec) {
            text_spaced(g, &kb_font_caption, (int16_t)(dx + M), (int16_t)(ry - HEAD_H + 10), sec, 1,
                        p->faint, 255);
        } else {
            kb_gfx_fill(g, (int16_t)(dx + M), (int16_t)ry, CW, 1, p->border, 255);
        }
        if (ry > TAB_Y || ry + set_row_h(ui, i) < CONTENT_Y - 4) {
            continue;
        }
        int16_t ty = text_mid(&kb_font_label, (int16_t)ry, ROW_H);
        kb_gfx_text(g, &kb_font_label, (int16_t)(dx + M), ty, setting_labels[i], SIZE_MAX, p->text,
                    255);
        int16_t right = (int16_t)(dx + KB_UI_W - M);
        if (setting_is_toggle(i)) {
            bool on = i == KB_UI_SET_NKRO ? ui->set.nkro : ui->set.agent_cards;
            toggle(g, p, (int16_t)(right - 44), (int16_t)(ry + 9), on);
            continue;
        }
        if (i == KB_UI_SET_THEME) {
            segmented(ui, g, p, (int16_t)(right - 112), (int16_t)(ry + 7));
            continue;
        }
        char v[16];
        kb_ui_setting_text(ui, i, v, sizeof(v));
        bool editing = ui->editing && f == i;
        int16_t vw = kb_gfx_text_width(&kb_font_body, v, SIZE_MAX);
        kb_gfx_text(g, &kb_font_body, (int16_t)(right - 22 - vw), ty, v, SIZE_MAX,
                    editing ? p->accent : p->muted, 255);
        const struct kb_image *chev =
            i == KB_UI_SET_DOG ? &kb_icon_chev_r
                               : (editing ? &kb_icon_chev_u : &kb_icon_chev_d);
        kb_gfx_image(g, chev, (int16_t)(right - 20), (int16_t)(ry + 12),
                     editing ? p->accent : p->faint, 255);
        if (editing) {
            int open = edit_open_h(ui);
            if (open > 8) {
                int16_t sy = (int16_t)(ry + ROW_H - 2);
                uint8_t a = (uint8_t)MIN(255, open * 255 / STEP_H);
                bool dp = ui->touching && ui->press_target == HIT(HIT_SETTING_DEC, i);
                bool ip = ui->touching && ui->press_target == HIT(HIT_SETTING_INC, i);
                kb_gfx_set_clip(g, 0, (int16_t)MAX(CONTENT_Y, sy),
                                KB_UI_W, (int16_t)MAX(0, MIN(open, TAB_Y - sy)));
                square_button(g, p, (int16_t)(dx + M + 6), sy, 56, 42, &kb_icon_minus, dp);
                square_button(g, p, (int16_t)(dx + KB_UI_W - M - 62), sy, 56, 42, &kb_icon_plus,
                              ip);
                kb_gfx_text_center(g, &kb_font_title, (int16_t)(dx + 120), (int16_t)(sy + 6), v,
                                   p->text, a);
                kb_gfx_set_clip(g, (int16_t)MAX(old_clip.x, 0), CONTENT_Y, KB_UI_W,
                                TAB_Y - CONTENT_Y);
            }
        }
    }
    bottom_fade(g, p);
    g->clip = old_clip;
    /* Scroll position */
    int ms = max_scroll(ui, KB_UI_SETTINGS);
    if (ms > 0) {
        int view = TAB_Y - CONTENT_Y;
        int th = MAX(20, view * view / (view + ms));
        int ty = CONTENT_Y + (view - th) * ui->scroll[KB_UI_SETTINGS] / ms;
        kb_gfx_round_rect(g, (int16_t)(dx + KB_UI_W - 4), (int16_t)ty, 3, (int16_t)th, 1, p->border,
                          255);
    }
    draw_page_title(g, p, dx, "Settings", NULL);
}

/* ---- Inbox ---- */

static void ago(char *buf, size_t size, uint32_t ms)
{
    uint32_t s = ms / 1000u;
    if (s < 60u) {
        snprintf(buf, size, "now");
    } else if (s < 3600u) {
        snprintf(buf, size, "%um ago", (unsigned)(s / 60u));
    } else {
        snprintf(buf, size, "%uh ago", (unsigned)(s / 3600u));
    }
}

static void draw_inbox(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p, int dx)
{
    bool knob = kb_ui_wants_knob(ui, ui->now) && ui->page == KB_UI_INBOX;
    int count = 0;
    for (int i = 0; i < KB_UI_HISTORY; i++) {
        count += ui->history[i].used;
    }
    if (count == 0) {
        draw_page_title(g, p, dx, "Inbox", NULL);
        kb_gfx_round_rect(g, (int16_t)(dx + 54), 166, 132, 12, 6, p->rug, 255);
        draw_custom_dog(ui, g, &kb_icon_dog_sleep_120, &kb_icon_dog_sleep_120_acc,
                        (int16_t)(dx + 60), 112, 255);
        int z = pulse(ui->now, 2400);
        kb_gfx_text(g, &kb_font_label, (int16_t)(dx + 178), (int16_t)(96 - z / 40), "z", SIZE_MAX,
                    p->faint, 255);
        kb_gfx_text_center(g, &kb_font_label, (int16_t)(dx + 120), 190, "Nothing to sniff out",
                           p->text, 255);
        text_center_wrapped(g, &kb_font_caption, (int16_t)(dx + 120), 216,
                            "Requests from your AI tools land here.", 200, 2, p->muted, 255);
        return;
    }

    struct kb_rect old_clip = g->clip;
    kb_gfx_set_clip(g, (int16_t)MAX(old_clip.x, 0), CONTENT_Y, KB_UI_W, TAB_Y - CONTENT_Y);
    int top = CONTENT_Y + 4 - ui->scroll[KB_UI_INBOX];
    for (int i = 0; i < count; i++) {
        const struct kb_ui_history *h = &ui->history[i];
        int16_t ry = (int16_t)(top + i * 58);
        if (ry > TAB_Y || ry + 52 < CONTENT_Y - 4) {
            continue;
        }
        bool pressed = ui->touching && ui->press_target == HIT(HIT_INBOX_ROW, i);
        kb_gfx_round_rect(g, (int16_t)(dx + M), ry, CW, 52, 14, pressed ? p->surface2 : p->surface,
                          255);
        if (knob && ui->focus[KB_UI_INBOX] == i) {
            focus_ring(g, p, (int16_t)(dx + M), ry, CW, 52, 14);
        }
        draw_badge(g, p, h->source, (int16_t)(dx + M + 22), (int16_t)(ry + 26), 14, 255);
        kb_gfx_text_fit(g, &kb_font_label, (int16_t)(dx + M + 44), (int16_t)(ry + 5), h->title, 136,
                        p->text, 255);
        char sub[64], when[12];
        ago(when, sizeof(when), ui->now - h->at_ms);
        if (h->outcome == 1 && h->kind == KB_AGENT_CHOICE) {
            snprintf(sub, sizeof(sub), "%s %c %s", h->answer, (char)KB_CHAR_U2022, when);
        } else if (h->outcome == 0 && h->kind != KB_AGENT_NOTIFY) {
            snprintf(sub, sizeof(sub), "Tap to answer");
        } else {
            snprintf(sub, sizeof(sub), "%s %c %s", kb_agent_source_name(h->source),
                     (char)KB_CHAR_U2022, when);
        }
        kb_gfx_text_fit(g, &kb_font_caption, (int16_t)(dx + M + 44), (int16_t)(ry + 28), sub, 136,
                        p->muted, 255);

        /* The outcome, as an icon in its colour */
        int16_t ox = (int16_t)(dx + KB_UI_W - M - 32);
        int16_t oy = (int16_t)(ry + 14);
        switch (h->outcome) {
        case 1:
            kb_gfx_circle(g, (int16_t)(ox + 12), (int16_t)(oy + 12), 12, p->sage_soft, 255);
            kb_gfx_image(g, &kb_icon_check, (int16_t)(ox + 1), (int16_t)(oy + 1), p->sage, 255);
            break;
        case 2:
            kb_gfx_circle(g, (int16_t)(ox + 12), (int16_t)(oy + 12), 12, p->danger_soft, 255);
            kb_gfx_image(g, &kb_icon_cross, (int16_t)(ox + 1), (int16_t)(oy + 1), p->danger, 255);
            break;
        case 3:
            kb_gfx_circle(g, (int16_t)(ox + 12), (int16_t)(oy + 12), 12, p->surface2, 255);
            kb_gfx_image(g, &kb_icon_terminal, (int16_t)(ox + 2), (int16_t)(oy + 2), p->muted, 255);
            break;
        case 4:
            kb_gfx_circle(g, (int16_t)(ox + 12), (int16_t)(oy + 12), 12, p->ochre_soft, 255);
            kb_gfx_image(g, &kb_icon_clock, (int16_t)(ox + 4), (int16_t)(oy + 4), p->ochre_text, 255);
            break;
        default:
            if (h->kind == KB_AGENT_NOTIFY) {
                kb_gfx_image(g, &kb_icon_bell, (int16_t)(ox + 2), (int16_t)(oy + 2), p->faint, 255);
            } else { /* waiting */
                int ph = pulse(ui->now, 1400);
                kb_gfx_circle(g, (int16_t)(ox + 12), (int16_t)(oy + 12), (int16_t)(6 + ph / 64),
                              p->accent, (uint8_t)(70 - ph / 4));
                kb_gfx_circle(g, (int16_t)(ox + 12), (int16_t)(oy + 12), 5, p->accent, 255);
            }
            break;
        }
    }
    bottom_fade(g, p);
    g->clip = old_clip;
    char n[24];
    snprintf(n, sizeof(n), "%d recent", count);
    draw_page_title(g, p, dx, "Inbox", n);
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

/* ---- Agent cards ---- */

/* Card geometry, shared by drawing and hit testing. Screen coordinates. */
struct card_layout {
    int16_t sy; /* the card's top */
    int16_t banner_y;
    int16_t title_y, title_lines;
    int16_t body_y, body_h, body_lines, line_h;
    int16_t hint_y;
    int16_t track_y; /* the swipe track's top, 0 if none */
    int16_t opts_top; /* the top of the answers: the content ends above it */
    bool more;        /* a tap shows more than the card does */
    int16_t cx;      /* the question shifts with the paw */
    int16_t opt_x[KB_AGENT_MAX_OPTIONS], opt_y[KB_AGENT_MAX_OPTIONS];
    int16_t opt_w[KB_AGENT_MAX_OPTIONS], opt_h[KB_AGENT_MAX_OPTIONS];
};

static const struct kb_font *body_font(const struct kb_agent_card *c)
{
    return (c->flags & KB_AGENT_FLAG_MONO) ? &kb_font_mono : &kb_font_body;
}

/* The body's wrap width: the monospaced body leaves room for its gutter. */
static int16_t body_width(const struct kb_agent_card *c)
{
    return (int16_t)((c->flags & KB_AGENT_FLAG_MONO) ? 184 : 192);
}

static void card_layout(const struct kb_ui *ui, struct card_layout *L, int16_t sy)
{
    const struct kb_agent_card *c = &ui->card;
    memset(L, 0, sizeof(*L));
    L->sy = sy;
    bool danger = c->flags & KB_AGENT_FLAG_DANGER;
    L->banner_y = (int16_t)(sy + 58);
    L->title_y = (int16_t)(sy + (danger ? 94 : 62));
    L->title_lines = (int16_t)MIN(2, MAX(1, kb_gfx_wrap_count(&kb_font_title, c->title, CW)));

    int16_t bottom = (int16_t)(sy + KB_UI_H - 12);
    int n = c->option_count;
    int16_t top_of_opts = bottom;
    if (c->kind == KB_AGENT_CHOICE) {
        for (int i = n - 1; i >= 0; i--) {
            L->opt_h[i] = 44;
            top_of_opts = (int16_t)(top_of_opts - 44);
            L->opt_x[i] = M;
            L->opt_w[i] = CW;
            L->opt_y[i] = top_of_opts;
            top_of_opts = (int16_t)(top_of_opts - 6);
        }
        top_of_opts = (int16_t)(top_of_opts + 6);
    } else if (n > 0) {
        int16_t row = (int16_t)(bottom - BTN_H);
        if (n == 1) {
            L->opt_x[0] = M, L->opt_w[0] = CW, L->opt_y[0] = row, L->opt_h[0] = BTN_H;
        } else if (!has_track(c)) {
            /* Routine approvals use crisp side-by-side Deny | Allow buttons. */
            int16_t bw = (int16_t)((CW - 8) / 2);
            L->opt_x[n - 1] = M, L->opt_w[n - 1] = bw, L->opt_y[n - 1] = row, L->opt_h[n - 1] = BTN_H;
            L->opt_x[0] = (int16_t)(M + bw + 8), L->opt_w[0] = bw, L->opt_y[0] = row;
            L->opt_h[0] = BTN_H;
            int16_t y = row;
            for (int i = n - 2; i >= 1; i--) {
                y = (int16_t)(y - 8 - 42);
                L->opt_x[i] = M, L->opt_w[i] = CW, L->opt_y[i] = y, L->opt_h[i] = 42;
            }
            row = y;
        } else {
            /* Risky approvals: left-to-right slide guardrail below a dedicated Deny button. */
            row = (int16_t)(bottom - TRACK_H);
            L->track_y = row;
            row = (int16_t)(row - 8 - 44);
            L->opt_x[n - 1] = M, L->opt_w[n - 1] = CW, L->opt_y[n - 1] = row, L->opt_h[n - 1] = 44;
            int16_t y = row;
            for (int i = n - 2; i >= 1; i--) {
                y = (int16_t)(y - 8 - 42);
                L->opt_x[i] = M, L->opt_w[i] = CW, L->opt_y[i] = y, L->opt_h[i] = 42;
            }
            row = y;
        }
        top_of_opts = row;
    }
    L->opts_top = top_of_opts;

    L->body_y = (int16_t)(L->title_y + L->title_lines * kb_font_title.line + 8);
    int16_t region_top = L->title_y;
    L->line_h = (int16_t)((c->flags & KB_AGENT_FLAG_MONO) ? 17 : kb_font_body.line);
    int need = c->body[0] ? kb_gfx_wrap_count(body_font(c), c->body, body_width(c)) : 0;
    int16_t avail_tight = (int16_t)(top_of_opts - 10 - L->body_y);
    int fit_tight = MAX(0, (avail_tight - 16) / L->line_h);
    if (c->kind == KB_AGENT_CHOICE) {
        fit_tight = MIN(fit_tight, 2);
    }
    bool will_need_hint = (danger && c->kind == KB_AGENT_APPROVE) || c->info[0] || need > fit_tight;
    L->hint_y = (int16_t)(top_of_opts - (will_need_hint ? 24 : 4));
    int16_t avail = (int16_t)(L->hint_y - 6 - L->body_y);
    int fit = MAX(0, (avail - 16) / L->line_h);
    if (c->kind == KB_AGENT_CHOICE) {
        fit = MIN(fit, 2);
    }
    L->body_lines = (int16_t)MIN(need, fit);
    L->more = c->info[0] || need > L->body_lines;
    L->body_h = (int16_t)(L->body_lines ? L->body_lines * L->line_h + 16 : 0);
    /* Balance the question and its body in the space above the buttons. */
    int16_t block = (int16_t)(L->body_y - L->title_y + L->body_h);
    int16_t spare = (int16_t)(L->hint_y - 10 - region_top - block);
    if (spare > 0) {
        int16_t shift = (int16_t)(spare * 2 / 5);
        L->title_y = (int16_t)(L->title_y + shift);
        L->body_y = (int16_t)(L->body_y + shift);
    }
}

/* How far the card is lifted by a swipe up (0 or less). */
static int lift_now(const struct kb_ui *ui)
{
    if (ui->lifting) {
        return ui->lift_dy;
    }
    int t = progress(&ui->lift_anim, ui->now);
    if (ui->ignoring) {
        return lerp(ui->lift_from, -KB_UI_H - 8, ease_in(t));
    }
    return lerp(ui->lift_from, 0, ease_back(t));
}

static int16_t sheet_y_now(const struct kb_ui *ui)
{
    uint32_t el = ui->now - ui->card_anim.start;
    int t = ease_out((int)MIN(256u, el * 256u / CARD_IN_MS));
    int y = lerp(KB_UI_H, 0, t);
    if (ui->closing) {
        int c = ease_in(progress(&ui->close_anim, ui->now));
        y = lerp(0, KB_UI_H + 4, c);
    }
    return (int16_t)(y + lift_now(ui));
}

/* Card contents rise in one after another as the card arrives. */
static void stagger(const struct kb_ui *ui, int k, int16_t *dy, uint8_t *a)
{
    uint32_t el = ui->now - ui->card_anim.start;
    int32_t t = (int32_t)el - (int32_t)(CARD_IN_MS * 2 / 3) - k * (int32_t)STAGGER_MS;
    if (ui->closing || ui->result) {
        t = 1000;
    }
    int pr = t <= 0 ? 0 : (int)MIN(256, t * 256 / 220);
    int e = ease_out(pr);
    *dy = (int16_t)(14 * (256 - e) / 256);
    *a = (uint8_t)MIN(255, pr * 255 / 256);
}

static uint32_t darker(uint32_t c)
{
    return kb_gfx_mix(c, 0x000000, 24);
}

static void option_button(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                          uint8_t i, int16_t x, int16_t y, int16_t w, int16_t h, bool pressed,
                          uint8_t a)
{
    const struct kb_agent_card *c = &ui->card;
    int16_t yy = (int16_t)(y + (pressed ? 2 : 0));
    /* By touch nothing is picked until it's tapped; the knob shows its pick. */
    bool sel = i == ui->card_sel && (ui->card_knob || c->kind != KB_AGENT_CHOICE);

    if (c->kind == KB_AGENT_CHOICE) {
        uint32_t fill = sel ? p->accent_soft : p->surface2;
        kb_gfx_round_rect(g, x, yy, w, h, 14, pressed ? darker(fill) : fill, a);
        int16_t cy = (int16_t)(yy + h / 2);
        kb_gfx_circle(g, (int16_t)(x + 22), cy, 10, sel ? p->accent : p->border, a);
        kb_gfx_circle(g, (int16_t)(x + 22), cy, 8, sel ? p->accent : fill, a);
        if (sel) {
            kb_gfx_circle(g, (int16_t)(x + 22), cy, 4, p->on_accent, a);
        }
        kb_gfx_text_fit(g, sel ? &kb_font_label : &kb_font_body, (int16_t)(x + 42),
                        text_mid(&kb_font_label, yy, h), c->options[i], (int16_t)(w - 54), p->text,
                        a);
        return;
    }

    bool deny = option_is_deny(c, i);
    bool confirm = option_needs_confirm(c, i);
    bool primary = i == 0 && !confirm;
    const char *label = c->options[i];
    uint32_t fill, text, icon_c;
    const struct kb_image *ic = NULL;
    bool armed = confirm && i == ui->card_sel && (int32_t)(ui->armed_until - ui->now) > 0;

    if (primary) {
        fill = p->sage;
        text = icon_c = p->on_fill;
        ic = &kb_icon_check;
        kb_gfx_shadow(g, x, yy, w, h, 14, 4, fill, pressed ? 20 : 50);
        kb_gfx_round_rect(g, x, yy, w, h, 14, pressed ? darker(fill) : fill, a);
    } else if (confirm) {
        text = icon_c = p->danger;
        label = armed ? "Press again" : (i == 0 ? "Hold to allow" : label);
        kb_gfx_round_rect(g, x, yy, w, h, 14, armed ? p->danger_soft : p->surface, a);
        kb_gfx_round_outline(g, x, yy, w, h, 14, 2, p->danger, a);
    } else if (deny) {
        fill = p->surface2;
        text = p->text;
        icon_c = p->danger;
        ic = &kb_icon_cross;
        kb_gfx_round_rect(g, x, yy, w, h, 14, pressed ? darker(fill) : fill, a);
        kb_gfx_round_outline(g, x, yy, w, h, 14, 1, p->border, a);
    } else {
        fill = p->surface2;
        text = icon_c = p->text;
        kb_gfx_round_rect(g, x, yy, w, h, 14, pressed ? darker(fill) : fill, a);
        kb_gfx_round_outline(g, x, yy, w, h, 14, 1, p->border, a);
    }

    const struct kb_font *f = &kb_font_label;
    int16_t tw = kb_gfx_text_width(f, label, SIZE_MAX);
    if (tw > w - 16) {
        f = &kb_font_caption;
        tw = kb_gfx_text_width(f, label, SIZE_MAX);
    }
    int16_t total = (int16_t)(tw + (ic ? 26 : 0));
    if (total > w - 16) {
        ic = NULL;
        total = tw;
    }
    int16_t sx = (int16_t)(x + (w - MIN(total, w - 16)) / 2);
    int16_t ty = text_mid(f, yy, h);
    if (ic) {
        kb_gfx_image(g, ic, sx, (int16_t)(yy + (h - ic->h) / 2), icon_c, a);
        sx = (int16_t)(sx + 26);
    }
    kb_gfx_text_fit(g, f, sx, ty, label, (int16_t)(w - 16), text, a);

    /* Holding fills the risky button from the left. */
    if (confirm && ui->holding && i == ui->card_sel) {
        int t = progress(&ui->hold_anim, ui->now);
        int16_t fw = (int16_t)(w * t / 256);
        if (fw > 0) {
            struct kb_rect old = g->clip;
            int16_t cx0 = (int16_t)MAX(old.x, x), cx1 = (int16_t)MIN(old.x + old.w, x + fw);
            if (cx1 > cx0) {
                kb_gfx_set_clip(g, cx0, old.y, (int16_t)(cx1 - cx0), old.h);
                kb_gfx_round_rect(g, x, yy, w, h, 14, p->danger, 255);
                kb_gfx_text_fit(g, f, (int16_t)(x + (w - tw) / 2), ty, label, (int16_t)(w - 16),
                                p->on_fill, 255);
                g->clip = old;
            }
        }
    }
}

/* One line of the terminal box: +/- lines of a diff get colour and a bar. */
static void draw_body(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                      const struct card_layout *L, uint8_t a)
{
    const struct kb_agent_card *c = &ui->card;
    bool mono = c->flags & KB_AGENT_FLAG_MONO;
    const struct kb_font *f = body_font(c);
    int16_t bx = (int16_t)(M + L->cx), bw = CW;
    kb_gfx_round_rect(g, bx, L->body_y, bw, L->body_h, 12, mono ? TERM_BG : p->surface2, a);
    if (mono && p == &den) { /* the dark box needs an edge on a dark card */
        kb_gfx_round_outline(g, bx, L->body_y, bw, L->body_h, 12, 1, p->border, a);
    }
    struct kb_rect old = g->clip;
    int16_t cy0 = (int16_t)MAX(old.y, L->body_y), cy1 = (int16_t)MIN(old.y + old.h,
                                                                    L->body_y + L->body_h);
    if (cy1 <= cy0) {
        return;
    }
    kb_gfx_set_clip(g, bx, cy0, bw, (int16_t)(cy1 - cy0));

    const char *s = c->body;
    int line = 0, drawn = 0;
    char kind = 0;
    bool line_start = true;
    int16_t tx = (int16_t)(bx + (mono ? 24 : 12));
    while (*s && drawn < L->body_lines) {
        const char *next;
        size_t n = kb_gfx_wrap(f, s, body_width(c), &next);
        if (next == s) {
            break;
        }
        if (line_start) {
            kind = mono && (s[0] == '+' || s[0] == '-') ? s[0] : 0;
        }
        if (line >= ui->card_scroll) {
            int16_t ly = (int16_t)(L->body_y + 8 + drawn * L->line_h);
            uint32_t ink = mono ? TERM_INK : p->text;
            if (kind == '+') {
                ink = TERM_ADD;
                kb_gfx_fill(g, (int16_t)(bx + 6), ly, 2, L->line_h, TERM_ADD, a);
            } else if (kind == '-') {
                ink = TERM_DEL;
                kb_gfx_fill(g, (int16_t)(bx + 6), ly, 2, L->line_h, TERM_DEL, a);
            } else if (mono && line == 0) {
                kb_gfx_text(g, &kb_font_mono, (int16_t)(bx + 10), ly, "$", 1, TERM_PROMPT, a);
            }
            kb_gfx_text(g, f, tx, ly, s, n, ink, a);
            drawn++;
        }
        line_start = next[-1] == '\n' || n == 0;
        line++;
        s = next;
    }
    g->clip = old;

    int total = kb_gfx_wrap_count(f, c->body, body_width(c));
    if (total > L->body_lines && L->body_lines >= 2) {
        /* More below: fade the last line, and show where we are. */
        if (ui->card_scroll + L->body_lines < total) {
            uint32_t bgc = mono ? TERM_BG : p->surface2;
            for (int i = 0; i < 14; i++) {
                kb_gfx_fill(g, (int16_t)(bx + 10), (int16_t)(L->body_y + L->body_h - 20 + i),
                            (int16_t)(bw - 20), 1, bgc, (uint8_t)(i * a / 14));
            }
        }
        int16_t track = (int16_t)(L->body_h - 16);
        int16_t th = (int16_t)MAX(12, track * L->body_lines / total);
        int16_t ty = (int16_t)(L->body_y + 8 +
                               (track - th) * ui->card_scroll / MAX(1, total - L->body_lines));
        kb_gfx_round_rect(g, (int16_t)(bx + bw - 7), ty, 3, th, 1, mono ? TERM_DIM : p->faint, a);
    }
}

/* The details view's scrolling area, between the back button and the answers. */
static void details_area(const struct kb_ui *ui, const struct card_layout *L, int16_t *top,
                         int16_t *bottom)
{
    const struct kb_agent_card *c = &ui->card;
    *top = (int16_t)(L->sy + 56);
    int16_t ans_top = L->track_y ? L->opt_y[c->option_count - 1] : L->opts_top;
    *bottom = (int16_t)(ans_top - 8);
}

/* How far the details have slid in over the question: 0 to 256. */
static int details_prog(const struct kb_ui *ui)
{
    int t = ease_out(progress(&ui->details_anim, ui->now));
    return ui->details ? t : 256 - t;
}

/* One "Label" and its value, wrapped. Returns the height used. */
static int detail_fact(struct kb_gfx *g, const struct palette *p, int16_t x, int16_t y,
                       const char *label, size_t label_len, const char *value, size_t value_len,
                       uint8_t a)
{
    char buf[KB_AGENT_INFO_MAX];
    int h = 0;
    if (label_len) {
        snprintf(buf, sizeof(buf), "%.*s", (int)label_len, label);
        if (g) {
            kb_gfx_text(g, &kb_font_caption, x, y, buf, SIZE_MAX, p->muted, a);
        }
        h += 18;
    }
    snprintf(buf, sizeof(buf), "%.*s", (int)value_len, value);
    int lines = kb_gfx_wrap_count(&kb_font_body, buf, CW);
    if (g) {
        kb_gfx_text_wrapped(g, &kb_font_body, x, (int16_t)(y + h), buf, CW, 0, lines,
                            kb_font_body.line, p->text, a);
    }
    return h + lines * kb_font_body.line + 10;
}

static void ago(char *buf, size_t size, uint32_t ms);

/*
 * The details behind a tap: the whole question and request, the agent's
 * "Label: value" lines (why, the folder, the tool), and when it was asked.
 * g NULL measures. Returns the height.
 */
static int details_content(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                           int16_t x, int16_t y, uint8_t a)
{
    const struct kb_agent_card *c = &ui->card;
    int16_t y0 = y;
    int tl = kb_gfx_wrap_count(&kb_font_title, c->title, CW);
    if (g) {
        kb_gfx_text_wrapped(g, &kb_font_title, x, y, c->title, CW, 0, tl, kb_font_title.line, p->text,
                            a);
    }
    y = (int16_t)(y + tl * kb_font_title.line + 10);
    if (c->body[0]) {
        struct card_layout Lb;
        memset(&Lb, 0, sizeof(Lb));
        Lb.line_h = (int16_t)((c->flags & KB_AGENT_FLAG_MONO) ? 17 : kb_font_body.line);
        Lb.body_lines = (int16_t)kb_gfx_wrap_count(body_font(c), c->body, body_width(c));
        Lb.body_h = (int16_t)(Lb.body_lines * Lb.line_h + 16);
        Lb.body_y = y;
        Lb.cx = (int16_t)(x - M);
        if (g) {
            draw_body(ui, g, p, &Lb, a);
        }
        y = (int16_t)(y + Lb.body_h + 14);
    }
    /* The agent's lines: "Why: run the tests first" */
    for (const char *s = c->info; *s;) {
        const char *end = strchr(s, '\n');
        size_t n = end ? (size_t)(end - s) : strlen(s);
        const char *colon = NULL;
        for (size_t i = 0; i + 1 < n && i < 20; i++) {
            if (s[i] == ':' && s[i + 1] == ' ') {
                colon = s + i;
                break;
            }
        }
        if (n) {
            if (colon) {
                y = (int16_t)(y + detail_fact(g, p, x, y, s, (size_t)(colon - s), colon + 2,
                                              n - (size_t)(colon - s) - 2, a));
            } else {
                y = (int16_t)(y + detail_fact(g, p, x, y, "", 0, s, n, a));
            }
        }
        s += n + (end ? 1 : 0);
    }
    if (c->detail[0]) {
        y = (int16_t)(y + detail_fact(g, p, x, y, "Where", 5, c->detail, strlen(c->detail), a));
    }
    char when[24];
    ago(when, sizeof(when), ui->now - c->shown_ms);
    y = (int16_t)(y + detail_fact(g, p, x, y, "Asked", 5, when, strlen(when), a));
    return y - y0;
}

static int details_max_scroll(const struct kb_ui *ui, const struct card_layout *L)
{
    int16_t top, bottom;
    details_area(ui, L, &top, &bottom);
    return MAX(0, details_content(ui, NULL, NULL, M, 0, 0) - (bottom - top));
}

static void draw_details(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                         const struct card_layout *L, int16_t dx, uint8_t a)
{
    int16_t top, bottom;
    details_area(ui, L, &top, &bottom);
    /* Back, in the header where the agent's name was */
    int16_t by = (int16_t)(L->sy + 14);
    bool pressed = ui->touching && ui->press_target == HIT(HIT_DETAILS_BACK, 0);
    kb_gfx_round_rect(g, (int16_t)(M + dx), by, 96, 34, 17, pressed ? p->surface3 : p->surface2, a);
    kb_gfx_image(g, &kb_icon_chev_l, (int16_t)(M + dx + 8), (int16_t)(by + 7), p->text, a);
    kb_gfx_text(g, &kb_font_label, (int16_t)(M + dx + 32), text_mid(&kb_font_label, by, 34), "Back",
                SIZE_MAX, p->text, a);

    struct kb_rect old = g->clip;
    int16_t cy0 = (int16_t)MAX(old.y, top), cy1 = (int16_t)MIN(old.y + old.h, bottom);
    if (cy1 <= cy0) {
        return;
    }
    kb_gfx_set_clip(g, old.x, cy0, old.w, (int16_t)(cy1 - cy0));
    int h = details_content(ui, g, p, (int16_t)(M + dx), (int16_t)(top + 4 - ui->details_scroll), a);
    /* Fades and a scroll bar when it doesn't all fit */
    int view = bottom - top;
    if (h > view) {
        if (ui->details_scroll > 0) {
            for (int i = 0; i < 12; i++) {
                kb_gfx_fill(g, 0, (int16_t)(top + i), KB_UI_W, 1, p->surface,
                            (uint8_t)((12 - i) * 255 / 12));
            }
        }
        if (ui->details_scroll < h - view) {
            for (int i = 0; i < 16; i++) {
                kb_gfx_fill(g, 0, (int16_t)(bottom - 16 + i), KB_UI_W, 1, p->surface,
                            (uint8_t)(i * 255 / 16));
            }
        }
        int16_t th = (int16_t)MAX(16, view * view / h);
        int16_t ty = (int16_t)(top + (view - th) * ui->details_scroll / MAX(1, h - view));
        kb_gfx_round_rect(g, (int16_t)(KB_UI_W - 5 + dx), ty, 3, th, 1, p->faint, a);
    }
    g->clip = old;
}

/*
 * Left-to-right slide guardrail on risky approvals: Deny is its own button above;
 * Allow requires sliding the thumb across to the right end and holding briefly.
 */
static void draw_track(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                       const struct card_layout *L, int16_t ty, uint8_t a)
{
    int dx = thumb_dx(ui);
    int f = CLAMP(dx * 256 / SWIPE_MAX, 0, 256); /* 0 rest .. 256 right end */
    int16_t cy = (int16_t)(ty + TRACK_H / 2);

    uint32_t fill = kb_gfx_mix(p->surface2, p->danger, f * (p == &den ? 80 : 60) / 256);
    kb_gfx_round_rect(g, M, ty, CW, TRACK_H, TRACK_H / 2, fill, a);
    kb_gfx_round_outline(g, M, ty, CW, TRACK_H, TRACK_H / 2, 1,
                         f > 180 ? p->danger : p->border, a);

    /* Progress fill trailing behind the thumb */
    int16_t px = (int16_t)(SWIPE_LEFT + dx);
    if (f > 6) {
        kb_gfx_round_rect(g, (int16_t)(M + 4), (int16_t)(cy - THUMB_R),
                          (int16_t)(px - (M + 4) + THUMB_R), 2 * THUMB_R, THUMB_R, p->danger,
                          (uint8_t)(a * MIN(f, 200) / 512));
    }

    /* Prompt text fades out as the thumb glides across */
    uint8_t la = (uint8_t)(a * CLAMP(256 - f * 2, 0, 256) / 256);
    const char *prompt = ui->holding ? "Keep holding..." : "Slide to allow";
    kb_gfx_text_center(g, &kb_font_body, (int16_t)(M + CW / 2 + 12),
                       text_mid(&kb_font_body, ty, TRACK_H), prompt, p->muted, la);
    kb_gfx_image(g, &kb_icon_check, (int16_t)(M + CW - 34), (int16_t)(cy - 11), p->danger,
                 (uint8_t)(a * 170 / 255));

    /* Thumb on the left, sliding right */
    uint32_t thumb = p->danger;
    int16_t r = (int16_t)(THUMB_R - 2 + (ui->swiping ? 2 : 0));
    kb_gfx_circle(g, px, (int16_t)(cy + 2), r, 0x000000, (uint8_t)(a / 6));
    kb_gfx_circle(g, px, cy, r, thumb, a);
    const struct kb_image *ic = f > 220 ? &kb_icon_check : &kb_icon_chev_r;
    kb_gfx_image(g, ic, (int16_t)(px - ic->w / 2), (int16_t)(cy - ic->h / 2), p->on_fill, a);

    /* Holding at the right end fills a crisp progress bar along the bottom edge. */
    if (ui->holding && ui->swiping) {
        int t = progress(&ui->hold_anim, ui->now);
        int16_t w = (int16_t)((CW - TRACK_H) * t / 256);
        kb_gfx_round_rect(g, M + TRACK_H / 2, (int16_t)(ty + TRACK_H - 7), (int16_t)MAX(4, w), 4, 2,
                          p->danger, a);
    }
    (void)L;
}

/*
 * Full-colour flat-editorial outcome art: Allowed hops for joy, Sent trots in
 * with the letter, Denied shakes and huffs, Timed out naps peacefully.
 */
enum { MOOD_HAPPY, MOOD_GRUMPY, MOOD_LETTER, MOOD_SLEEPY };

static void draw_dog(struct kb_gfx *g, uint8_t source, int mood, int16_t x, int16_t y, uint8_t a)
{
    static const struct kb_image *const art[] = {&kb_icon_res_happy, &kb_icon_res_grumpy,
                                                 &kb_icon_res_letter, &kb_icon_res_sleepy};
    (void)source;
    kb_gfx_image(g, art[mood], x, y, 0, a);
}

/*
 * The result dog's behaviour, el ms into the result: Allowed hops for joy,
 * Sent trots in with the letter, Denied huffs, Timed out naps.
 */
static void draw_mood(struct kb_gfx *g, const struct palette *p, uint8_t source, int mood,
                      int16_t top, uint32_t el)
{
    static const struct kb_image *const art[] = {&kb_icon_res_happy, &kb_icon_res_grumpy,
                                                 &kb_icon_res_letter, &kb_icon_res_sleepy};
    int in = (int)MIN(256u, el * 256u / 300u);
    uint8_t a = (uint8_t)MIN(255, in * 2);
    int16_t x = (int16_t)(120 - art[mood]->w / 2);
    int16_t y = (int16_t)(top + (mood == MOOD_SLEEPY ? 8 : 0));
    switch (mood) {
    case MOOD_HAPPY: {
        /* Two hops, then little sparks over its head */
        int16_t hop = 0;
        if (el < 760u) {
            uint32_t ph = el % 380u;
            int tri = (int)(ph < 190u ? ph : 380u - ph);
            hop = (int16_t)(tri * 10 / 190);
        }
        y = (int16_t)(y - hop);
        if (el > 260u) {
            int sa = (int)MIN(255u, (el - 260u) * 255u / 200u);
            int grow = (int)MIN(6u, (el - 260u) / 40u);
            for (int i = 0; i < 3; i++) {
                static const int16_t ang[3][2] = {{-10, -12}, {0, -16}, {10, -12}};
                int16_t sx = (int16_t)(120 + 28 + ang[i][0] * 2), sy0 = (int16_t)(top + 4);
                kb_gfx_line(g, (sx + ang[i][0] * (4 + grow) / 16) * 16,
                            (sy0 + ang[i][1] * (4 + grow) / 16) * 16,
                            (sx + ang[i][0] * (10 + grow) / 16) * 16,
                            (sy0 + ang[i][1] * (10 + grow) / 16) * 16, 2, p->ochre, (uint8_t)sa);
            }
        }
        break;
    }
    case MOOD_LETTER: {
        /* Trots in from the left with the letter, with motion lines behind */
        int t = ease_out(in);
        x = (int16_t)(x - 28 * (256 - t) / 256);
        y = (int16_t)(y - (int)((el / 110u) % 2u));
        if (el < 700u) {
            uint8_t la = (uint8_t)(200 - MIN(200u, el * 200u / 700u));
            for (int i = 0; i < 3; i++) {
                int16_t ly = (int16_t)(top + 26 + i * 8);
                kb_gfx_line(g, (x + 2 - 14 - i * 3) * 16, ly * 16, (x + 6) * 16, ly * 16, 2,
                            p->faint, la);
            }
        }
        break;
    }
    case MOOD_GRUMPY:
        /* Shakes its head, steps back, then lets out a huff */
        if (el > 420u) {
            x = (int16_t)(x + 4);
        }
        if (el > 200u && el < 420u) {
            x = (int16_t)(x + (((el - 200u) / 55u) % 2u ? 2 : -2));
        }
        if (el > 560u && el < 1150u) {
            int k = (int)((el - 560u) * 256u / 590u);
            uint8_t ha = (uint8_t)(k < 128 ? k * 2 : (256 - k) * 2);
            for (int i = 0; i < 3; i++) {
                int16_t hx = (int16_t)(x + 96 + k * 10 / 256), hy = (int16_t)(top + 26 + (i - 1) * 6);
                kb_gfx_line(g, hx * 16, hy * 16, (hx + 6) * 16, (hy + (i - 1) * 3) * 16, 2,
                            p->faint, ha);
            }
        }
        break;
    default: { /* MOOD_SLEEPY: breathing, and z's drifting up */
        y = (int16_t)(y + (int)((el / 600u) % 2u));
        for (int i = 0; i < 2; i++) {
            uint32_t t0 = 250u + (uint32_t)i * 350u;
            if (el > t0) {
                uint32_t k = MIN(700u, el - t0);
                int16_t zx = (int16_t)(120 + 38 + i * 9 + (int)k / 70);
                int16_t zy = (int16_t)(top + 16 - (int)k / 30 - i * 8);
                uint8_t za = (uint8_t)(k < 350u ? k * 255u / 350u : (700u - k) * 255u / 350u + 60u);
                kb_gfx_text(g, i ? &kb_font_label : &kb_font_caption, zx, zy, "z", SIZE_MAX,
                            p->muted, za);
            }
        }
        break;
    }
    }
    draw_dog(g, source, mood, x, y, a);
}

static void draw_result(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p,
                        int16_t sy)
{
    const struct kb_agent_card *c = &ui->card;
    int t = progress(&ui->result_anim, ui->now);
    uint32_t el = ui->now - ui->result_anim.start;
    int e = (int)MIN(256u, el * 256u / 160u); /* tint in over 160 ms */
    uint32_t col;
    const struct kb_image *ic;
    const struct kb_image *art = NULL; /* the agent's dachshund, acting out the outcome */
    int mood = MOOD_HAPPY;
    const char *word;
    char sub[64];
    const char *agent = kb_agent_source_name(c->source);
    switch (ui->result) {
    case 1:
        col = p->sage;
        ic = &kb_icon_check;
        art = c->kind == KB_AGENT_CHOICE ? &kb_icon_res_letter : &kb_icon_res_happy;
        mood = c->kind == KB_AGENT_CHOICE ? MOOD_LETTER : MOOD_HAPPY;
        if (c->kind == KB_AGENT_CHOICE) {
            word = "Sent";
            snprintf(sub, sizeof(sub), "%s", c->options[ui->result_choice]);
        } else if (ui->result_choice > 0) {
            word = "Allowed";
            snprintf(sub, sizeof(sub), "%s", c->options[ui->result_choice]);
        } else {
            word = "Allowed";
            snprintf(sub, sizeof(sub), "%s will go ahead", agent);
        }
        break;
    case 2:
        col = p->danger;
        ic = &kb_icon_cross;
        art = &kb_icon_res_grumpy;
        mood = MOOD_GRUMPY;
        word = "Denied";
        snprintf(sub, sizeof(sub), "%s won't do it", agent);
        break;
    case 3:
        col = p->ochre;
        ic = &kb_icon_terminal_lg;
        word = "On your computer";
        snprintf(sub, sizeof(sub), "Answer it there");
        break;
    default:
        col = p->ochre;
        ic = &kb_icon_clock;
        art = &kb_icon_res_sleepy;
        mood = MOOD_SLEEPY;
        word = "Timed out";
        snprintf(sub, sizeof(sub), "Answer it on your computer");
        break;
    }
    uint32_t tint = kb_gfx_mix(p->surface, col, p == &den ? 46 : 40);
    kb_gfx_fill(g, 0, (int16_t)(sy + 4), KB_UI_W, (int16_t)(KB_UI_H - sy - 4), tint,
                (uint8_t)MIN(255, e));

    int16_t cy = (int16_t)(sy + 128);
    /* A ripple goes out once, then the disc pops in. */
    uint32_t rel = el > 60u ? el - 60u : 0u;
    if (rel < 560u) {
        int rp = ease_out((int)(rel * 256u / 560u));
        int16_t rr = (int16_t)(40 + rp * 70 / 256);
        kb_gfx_round_outline(g, (int16_t)(120 - rr), (int16_t)(cy - rr), (int16_t)(rr * 2),
                             (int16_t)(rr * 2), rr, 3, col, (uint8_t)((256 - rp) * 160 / 256));
    }
    int pop = ease_back((int)MIN(256u, el * 256u / 340u));
    int16_t r = (int16_t)(38 * pop / 256);
    if (art) {
        /* Full-colour mascot centred on a tinted disc; outcome badge sits on the rim. */
        int16_t dr = (int16_t)(56 * pop / 256);
        if (dr > 0) {
            uint32_t disc = p == &den ? kb_gfx_mix(kb_gfx_mix(tint, col, 55), 0xF3EADC, 95)
                                      : kb_gfx_mix(tint, col, 55);
            kb_gfx_circle(g, 120, cy, dr, disc, 255);
        }
        draw_mood(g, p, c->source, mood, (int16_t)(cy - 38), el);
        if (pop > 150) {
            int16_t bx = 120 + 44, by = (int16_t)(cy + 36);
            kb_gfx_circle(g, bx, by, 17, tint, 255);
            kb_gfx_circle(g, bx, by, 14, col, 255);
            kb_gfx_image(g, ic, (int16_t)(bx - ic->w / 2), (int16_t)(by - ic->h / 2), p->on_fill,
                         255);
        }
        r = 0;
    }
    if (r > 0) {
        kb_gfx_circle(g, 120, cy, (int16_t)(r + 8), col, 60);
        kb_gfx_circle(g, 120, cy, r, col, 255);
    }
    if (pop > 150 && !art) {
        /* A little wag on Allowed */
        int16_t wag = 0;
        if (ui->result == 1 && el > 340u && el < 740u) {
            wag = (int16_t)(((el - 340u) / 100u) % 2u ? 2 : -2);
        }
        kb_gfx_image(g, ic, (int16_t)(120 - ic->w / 2 + wag), (int16_t)(cy - ic->h / 2), p->on_fill,
                     255);
    }
    int ta = (int)MIN(256u, rel * 256u / 260u);
    int16_t rise = (int16_t)(10 * (256 - ease_out(ta)) / 256);
    kb_gfx_text_center(g, &kb_font_title, 120, (int16_t)(cy + 52 + rise), word, p->text,
                       (uint8_t)MIN(255, ta));
    text_center_wrapped(g, &kb_font_body, 120, (int16_t)(cy + 86 + rise), sub, CW, 2, p->muted,
                        (uint8_t)MIN(255, ta));
    (void)t;
}

static void draw_card(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    const struct kb_agent_card *c = &ui->card;
    int16_t sy = sheet_y_now(ui);
    int open = (KB_UI_H - sy) * 256 / KB_UI_H;
    open = CLAMP(open, 0, 256);
    bool danger = c->flags & KB_AGENT_FLAG_DANGER;
    uint32_t agent_c = source_colour(p, c->source);

    if (sy > 0) {
        kb_gfx_fill(g, 0, 0, KB_UI_W, sy, p->scrim, (uint8_t)(open * 150 / 256));
    }
    if (sy < 0) {
        /* Lifted by a swipe up: the page shows below, with where the card is going. */
        int lift = -sy;
        int16_t bottom = (int16_t)(sy + KB_UI_H);
        kb_gfx_fill(g, 0, bottom, KB_UI_W, (int16_t)lift, p->scrim, 90);
        int k = MIN(256, lift * 256 / LIFT_GO);
        const char *msg = lift >= LIFT_GO ? "Let go: back to the Inbox" : "Later: back to the Inbox";
        int16_t tw = kb_gfx_text_width(&kb_font_label, msg, SIZE_MAX);
        int16_t pw = (int16_t)(tw + 50), px = (int16_t)(120 - pw / 2);
        int16_t py = (int16_t)(bottom + MAX(10, lift / 2 - 20));
        uint8_t pa = (uint8_t)MIN(255, k);
        kb_gfx_round_rect(g, px, py, pw, 40, 20, lift >= LIFT_GO ? p->accent : p->surface, pa);
        uint32_t ink = lift >= LIFT_GO ? p->on_accent : p->text;
        kb_gfx_image(g, &kb_icon_inbox, (int16_t)(px + 14), (int16_t)(py + 8), ink, pa);
        kb_gfx_text(g, &kb_font_label, (int16_t)(px + 42), text_mid(&kb_font_label, py, 40), msg,
                    SIZE_MAX, ink, pa);
        kb_gfx_shadow(g, 0, sy, KB_UI_W, KB_UI_H, 20, 10, 0x000000, 70);
        kb_gfx_round_rect(g, 0, sy, KB_UI_W, KB_UI_H, 20, p->surface, 255);
    } else {
        kb_gfx_shadow(g, 0, sy, KB_UI_W, KB_UI_H, 20, 10, 0x000000, 70);
        kb_gfx_round_rect_top(g, 0, sy, KB_UI_W, (int16_t)(KB_UI_H - sy + 30),
                              (int16_t)(sy > 0 ? 20 : 0), p->surface, 255);
    }
    if (danger) { /* a red edge says "careful" before anything is read */
        kb_gfx_round_rect_top(g, 0, sy, KB_UI_W, 6, 0, p->danger, 255);
    }

    struct card_layout L;
    card_layout(ui, &L, sy);
    int16_t dy;
    uint8_t a;

    /* Countdown: a bar across the top that drains, then turns ochre and red. */
    int32_t left_ms = (int32_t)(c->deadline_ms - ui->now);
    if (ui->result) {
        left_ms = MAX(0, (int32_t)(c->deadline_ms - ui->result_anim.start));
    }
    int secs = (int)((MAX(0, left_ms) + 999) / 1000);
    uint32_t total_ms = (uint32_t)c->timeout_s * 1000u;
    int32_t bw = (int32_t)(KB_UI_W * (int64_t)MAX(0, left_ms) / (int64_t)MAX(1u, total_ms));
    uint32_t bc = secs <= 5 ? p->danger : (secs <= 10 ? p->ochre : agent_c);
    kb_gfx_fill(g, 0, sy, KB_UI_W, 4, p->surface3, 255);
    kb_gfx_fill(g, 0, sy, (int16_t)bw, 4, bc, 255);

    /* Header: who is asking, countdown, and an explicit Defer pill button. */
    stagger(ui, 0, &dy, &a);
    int16_t hy = (int16_t)(sy + dy);
    bool show_defer = !ui->details && !ui->result;
    {
        uint8_t ha = (uint8_t)(a * (256 - details_prog(ui)) / 256); /* Back takes its place */
        draw_badge(g, p, c->source, M + 20, (int16_t)(hy + 32), 20, ha);
        kb_gfx_text(g, &kb_font_label, 60, (int16_t)(hy + 10), kb_agent_source_name(c->source),
                    SIZE_MAX, p->text, ha);
        if (c->detail[0]) {
            kb_gfx_text_fit(g, &kb_font_caption, 60, (int16_t)(hy + 33), c->detail, 118, p->muted,
                            ha);
        }
    }
    if (show_defer) {
        int16_t dx0 = (int16_t)(KB_UI_W - M - 44), dy0 = (int16_t)(hy + 8);
        bool dp = ui->touching && ui->press_target == HIT(HIT_CARD_DEFER, 0);
        kb_gfx_round_rect(g, dx0, dy0, 44, 26, 10, dp ? darker(p->surface2) : p->surface2, a);
        kb_gfx_round_outline(g, dx0, dy0, 44, 26, 10, 1, p->border, a);
        kb_gfx_image(g, &kb_icon_defer, (int16_t)(dx0 + 5), (int16_t)(dy0 + 5), p->muted, a);
        kb_gfx_text(g, &kb_font_caption, (int16_t)(dx0 + 23), (int16_t)(dy0 + 4), "PC", SIZE_MAX,
                    p->muted, a);
    }
    char s[16];
    snprintf(s, sizeof(s), "%ds", MIN(secs, 999));
    uint32_t warn = secs <= 5 ? p->danger : (secs <= 10 ? p->ochre_text : p->muted);
    uint8_t wa = a;
    if (secs <= 5 && !ui->result) {
        wa = (uint8_t)(a * (160 + pulse(ui->now, 1000) * 95 / 255) / 255);
    }
    int16_t sw = kb_gfx_text_width(&kb_font_label, s, SIZE_MAX);
    int16_t time_right = (int16_t)(KB_UI_W - M - (show_defer ? 50 : 0));
    kb_gfx_text(g, &kb_font_label, (int16_t)(time_right - sw), (int16_t)(hy + 10), s, SIZE_MAX,
                warn, wa);
    kb_gfx_image(g, &kb_icon_clock, (int16_t)(time_right - sw - 18), (int16_t)(hy + 14), warn, wa);

    /* How far the details have slid in over the question (0 to 256). */
    int dprog = details_prog(ui);
    int keep = 256 - dprog; /* the question fades as the details come in */
    if (dprog > 0) {
        draw_details(ui, g, p, &L, (int16_t)((256 - dprog) * 48 / 256), (uint8_t)MIN(255, dprog));
    }

    if (danger && keep > 0) {
        stagger(ui, 1, &dy, &a);
        a = (uint8_t)(a * keep / 256);
        int16_t by = (int16_t)(L.banner_y + dy);
        int16_t bx = (int16_t)(M + L.cx);
        kb_gfx_round_rect(g, bx, by, CW, 28, 10, p->danger_soft, a);
        kb_gfx_image(g, &kb_icon_warn, (int16_t)(bx + 9), (int16_t)(by + 5), p->danger, a);
        kb_gfx_text(g, &kb_font_caption, (int16_t)(bx + 33), (int16_t)(by + 5),
                    "Risky: check before you allow",
                    SIZE_MAX, p->text, a);
    }

    /* The question */
    stagger(ui, 1 + danger, &dy, &a);
    a = (uint8_t)(a * keep / 256);
    kb_gfx_text_wrapped(g, &kb_font_title, (int16_t)(M + L.cx), (int16_t)(L.title_y + dy), c->title,
                        CW, 0,
                        L.title_lines, kb_font_title.line, p->text, a);

    /* Body */
    if (L.body_h > 0) {
        stagger(ui, 2 + danger, &dy, &a);
        a = (uint8_t)(a * keep / 256);
        struct card_layout Lb = L;
        Lb.body_y = (int16_t)(L.body_y + dy);
        draw_body(ui, g, p, &Lb, a);
    }

    /* The hint line */
    stagger(ui, 3 + danger, &dy, &a);
    a = (uint8_t)(a * keep / 256);
    if (danger && c->kind == KB_AGENT_APPROVE) { /* say how a risky request is allowed */
        const char *hint = (int32_t)(ui->armed_until - ui->now) > 0
                               ? "Press OK again to allow"
                               : (ui->holding ? "Keep holding..." : "Slide right and hold to allow");
        kb_gfx_text_center(g, &kb_font_caption, 120, (int16_t)(L.hint_y + dy), hint, p->muted, a);
    } else if (L.more) {
        kb_gfx_text_center(g, &kb_font_caption, 120, (int16_t)(L.hint_y + dy), "Tap for details",
                           p->muted, a);
    }

    /* Options, and the knob's ring sliding between them */
    stagger(ui, 4 + danger, &dy, &a);
    if (L.track_y) {
        draw_track(ui, g, p, &L, (int16_t)(L.track_y + dy), a);
    }
    for (uint8_t i = 0; i < c->option_count; i++) {
        if (L.track_y && i == 0) {
            continue;
        }
        bool pressed = ui->touching && ui->press_target == HIT(HIT_CARD_OPT, i);
        /* Deny and the bottom track stay active even while reading details. */
        uint8_t oa = (L.track_y && !option_is_deny(c, i)) ? (uint8_t)(a * keep / 256) : a;
        if (oa) {
            option_button(ui, g, p, i, L.opt_x[i], (int16_t)(L.opt_y[i] + dy), L.opt_w[i],
                          L.opt_h[i], pressed, oa);
        }
    }
    bool on_track = L.track_y && ui->card_sel == 0;
    if (c->option_count && !ui->result && a > 200 && ui->card_knob && !on_track) {
        uint8_t from = MIN(ui->card_sel_prev, (uint8_t)(c->option_count - 1));
        uint8_t to = MIN(ui->card_sel, (uint8_t)(c->option_count - 1));
        int t = ease_out(progress(&ui->sel_anim, ui->now));
        struct kb_rect ra = {L.opt_x[from], L.opt_y[from], L.opt_w[from], L.opt_h[from]};
        struct kb_rect rb = {L.opt_x[to], L.opt_y[to], L.opt_w[to], L.opt_h[to]};
        struct kb_rect r = slide_rect(ra, rb, t);
        focus_ring(g, p, r.x, (int16_t)(r.y + dy), r.w, r.h, 14);
    }

    if (ui->result) {
        draw_result(ui, g, p, sy);
    }
}

static void draw_toast(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    uint32_t el = ui->now - ui->toast_anim.start;
    int in = ease_out((int)MIN(256u, el * 256u / TOAST_IN_MS));
    int out = el + TOAST_OUT_MS > TOAST_MS
                  ? ease_in((int)MIN(256u, (el + TOAST_OUT_MS - TOAST_MS) * 256u / TOAST_OUT_MS))
                  : 0;
    int16_t y = (int16_t)(lerp(-74, 8, in) - lerp(0, 84, out));
    const struct kb_agent_card *c = &ui->toast;

    /* Subtle top scrim lifts the banner cleanly off underlying page cards. */
    int scrim_h = MAX(0, y + 76);
    if (scrim_h > 0 && in > out) {
        kb_gfx_fill(g, 0, 0, KB_UI_W, (int16_t)scrim_h, p->scrim,
                    (uint8_t)((in - out) * 70 / 256));
    }
    kb_gfx_shadow(g, 8, y, 224, 64, 16, 8, 0x000000, 65);
    kb_gfx_round_rect(g, 8, y, 224, 64, 16, p->surface, 255);
    kb_gfx_round_outline(g, 8, y, 224, 64, 16, 1, p->border, 255);
    draw_badge(g, p, c->source, 32, (int16_t)(y + 32), 15, 255);
    kb_gfx_text_fit(g, &kb_font_label, 54, (int16_t)(y + 9), c->title, 164, p->text, 255);
    const char *sub = c->body[0] ? c->body : kb_agent_source_name(c->source);
    kb_gfx_text_fit(g, &kb_font_caption, 54, (int16_t)(y + 33), sub, 164, p->muted, 255);
    /* How long it stays */
    int left = 196 * (int)(TOAST_MS - MIN(el, TOAST_MS)) / (int)TOAST_MS;
    kb_gfx_round_rect(g, 22, (int16_t)(y + 57), (int16_t)MAX(2, left), 2, 1,
                      source_colour(p, c->source), 180);
}

static void draw_dog_customizer(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    int t = ease_out(progress(&ui->dog_anim, ui->now));
    int16_t sy = (int16_t)lerp(KB_UI_H, 0, t);
    kb_gfx_fill(g, 0, sy, KB_UI_W, (int16_t)(KB_UI_H - sy), p->bg, 255);

    /* Header: < Back (left), "My Dog" (center), Shuffle (right) */
    bool bp = ui->touching && ui->press_target == HIT(HIT_DOG_BACK, 0);
    bool sp = ui->touching && ui->press_target == HIT(HIT_DOG_SHUFFLE, 0);
    kb_gfx_round_rect(g, M, (int16_t)(sy + 10), 72, 30, 15, bp ? p->surface3 : p->surface2, 255);
    kb_gfx_image(g, &kb_icon_chev_l, (int16_t)(M + 6), (int16_t)(sy + 15), p->text, 255);
    kb_gfx_text(g, &kb_font_caption, (int16_t)(M + 28), (int16_t)(sy + 15), "Back", SIZE_MAX, p->text,
                255);
    kb_gfx_text_center(g, &kb_font_label, 120, (int16_t)(sy + 12), "My Dog", p->text, 255);
    kb_gfx_round_rect(g, (int16_t)(KB_UI_W - M - 44), (int16_t)(sy + 10), 44, 30, 15,
                      sp ? p->accent_soft : p->surface2, 255);
    kb_gfx_image(g, &kb_icon_shuffle, (int16_t)(KB_UI_W - M - 30), (int16_t)(sy + 17),
                 sp ? p->accent : p->muted, 255);

    /* Live mascot preview card */
    int16_t py = (int16_t)(sy + 48);
    kb_gfx_shadow(g, M, py, CW, 86, 16, 3, p->shadow, 14);
    kb_gfx_round_rect(g, M, py, CW, 86, 16, p->surface, 255);
    kb_gfx_round_rect(g, 52, (int16_t)(py + 64), 136, 3, 1, p->rug, 255);
    int16_t bob = (int16_t)((pulse(ui->now, 2400) > 128) ? -1 : 0);
    draw_custom_dog(ui, g, &kb_icon_dog_120, &kb_icon_dog_120_acc, 60, (int16_t)(py + 2 + bob), 255);
    char sub[40];
    snprintf(sub, sizeof(sub), "%s %c %s", kb_ui_dog_coat_name(ui->set.dog_coat),
             (char)KB_CHAR_U2022, kb_ui_dog_pattern_name(ui->set.dog_pattern));
    kb_gfx_text_center(g, &kb_font_caption, 120, (int16_t)(py + 68), sub, p->muted, 255);

    /* Row 0: 6 Coat swatches */
    int16_t cy0 = (int16_t)(sy + 157);
    for (int i = 0; i < KB_UI_DOG_COAT_COUNT; i++) {
        int16_t cx = (int16_t)(M + 18 + i * 36);
        bool sel = i == (ui->set.dog_coat % KB_UI_DOG_COAT_COUNT);
        if (sel) {
            kb_gfx_circle(g, cx, cy0, 15, p->accent, 255);
            kb_gfx_circle(g, cx, cy0, 13, p->bg, 255);
        }
        kb_gfx_circle(g, cx, cy0, 11, dog_coats[i].coat, 255);
        if (sel) {
            kb_gfx_image(g, &kb_icon_check, (int16_t)(cx - 11), (int16_t)(cy0 - 11), 0xFFFAF3, 255);
        }
    }

    /* Rows 1..3: Pattern, Neck, Head pickers */
    static const char *const rnames[3] = {"Pattern", "Neck", "Head"};
    const char *rvals[3] = {
        kb_ui_dog_pattern_name(ui->set.dog_pattern),
        kb_ui_dog_neck_name(ui->set.dog_neck),
        kb_ui_dog_head_name(ui->set.dog_head),
    };
    for (int r = 0; r < 3; r++) {
        int16_t ry = (int16_t)(sy + 178 + r * 34);
        kb_gfx_round_rect(g, M, ry, CW, 30, 12, p->surface, 255);
        kb_gfx_text(g, &kb_font_caption, (int16_t)(M + 12), (int16_t)(ry + 6), rnames[r], SIZE_MAX,
                    p->muted, 255);
        kb_gfx_image(g, &kb_icon_chev_l, 96, (int16_t)(ry + 5), p->muted, 255);
        kb_gfx_text_center(g, &kb_font_caption, 158, (int16_t)(ry + 6), rvals[r], p->text, 255);
        kb_gfx_image(g, &kb_icon_chev_r, 200, (int16_t)(ry + 5), p->muted, 255);
    }

    /* Row 4: 6 Accessory Accent swatches */
    int16_t cy4 = (int16_t)(sy + 297);
    for (int i = 0; i < KB_UI_HUE_COUNT; i++) {
        int16_t cx = (int16_t)(M + 18 + i * 36);
        bool sel = i == (ui->set.dog_accent % KB_UI_HUE_COUNT);
        if (sel) {
            kb_gfx_circle(g, cx, cy4, 15, p->text, 255);
            kb_gfx_circle(g, cx, cy4, 13, p->bg, 255);
        }
        kb_gfx_circle(g, cx, cy4, 11, hues[i], 255);
        if (sel) {
            kb_gfx_image(g, &kb_icon_check, (int16_t)(cx - 11), (int16_t)(cy4 - 11), 0xFFFAF3, 255);
        }
    }

    /* Knob focus ring */
    static const int16_t row_y[5] = {142, 178, 212, 246, 282};
    uint8_t fr = ui->dog_row % 5u;
    int ft = ease_out(progress(&ui->focus_anim, ui->now));
    int16_t fy = (int16_t)(sy + lerp(row_y[ui->dog_row_prev % 5u], row_y[fr], ft));
    if (ui->editing) {
        int glow = 150 + pulse(ui->now, 1200) * 105 / 255;
        kb_gfx_round_outline(g, M - 6, (int16_t)(fy - 6), CW + 12, 42, 16, 4, p->accent,
                             (uint8_t)(glow * 70 / 255));
    }
    focus_ring(g, p, M, fy, CW, 30, 12);
}

static void draw_splash(const struct kb_ui *ui, struct kb_gfx *g, const struct palette *p)
{
    int t = progress(&ui->splash, ui->now);
    uint32_t el = ui->now - ui->splash.start;
    kb_gfx_vgradient(g, 0, 0, KB_UI_W, KB_UI_H, p->bg, kb_gfx_mix(p->bg, p->ochre_soft, 170), 255);
    int fade_out = t > 216 ? (t - 216) * 256 / 40 : 0;
    int pop = ease_back((int)MIN(256u, el * 256u / 420u));
    uint8_t a = (uint8_t)CLAMP(MIN(256, (int)el * 256 / 160) - fade_out, 0, 255);
    int16_t ly = (int16_t)(70 + (256 - MIN(pop, 256)) * 24 / 256);
    kb_gfx_image(g, &kb_icon_logo_64, 88, ly, 0, a);
    int tw = (int)MIN(256u, el > 220u ? (el - 220u) * 256u / 300u : 0u);
    uint8_t a1 = (uint8_t)CLAMP(tw - fade_out, 0, 255);
    kb_gfx_text_center(g, &kb_font_display, 120, (int16_t)(146 + 10 * (256 - ease_out(tw)) / 256),
                       "Doghouse", p->text, a1);
    int bw = (int)MIN(256u, el > 420u ? (el - 420u) * 256u / 300u : 0u);
    uint8_t a2 = (uint8_t)CLAMP(bw - fade_out, 0, 255);
    int sp = 2 + 6 * (256 - ease_out(bw)) / 256; /* the letters settle together */
    int16_t w = spaced_width(&kb_font_label, "BOARDS", sp);
    text_spaced(g, &kb_font_label, (int16_t)(120 - w / 2), 198, "BOARDS", sp, p->accent, a2);
    /* A dachshund trots across the rug. */
    kb_gfx_round_rect(g, 24, 266, KB_UI_W - 48, 3, 1, p->rug, a2);
    int16_t dx = (int16_t)(-50 + (int)el * 300 / (int)MAX(1u, ui->splash.dur));
    bool b = (el / 110u) % 2u;
    draw_custom_dog(ui, g, b ? &kb_icon_dog_trot_b : &kb_icon_dog_trot_a,
                    b ? &kb_icon_dog_trot_b_acc : &kb_icon_dog_trot_a_acc, dx,
                    (int16_t)(243 - (b ? 1 : 0)), a2);
}

void kb_ui_draw(const struct kb_ui *ui, struct kb_gfx *g)
{
    const struct palette *p = pal(ui);
    kb_gfx_clear(g, p->bg);

    if (anim_running(&ui->splash, ui->now)) {
        draw_splash(ui, g, p);
        return;
    }

    /* A full-screen card or open customizer hides the pages behind it. */
    bool covered = (ui->card_open && sheet_y_now(ui) == 0) ||
                   (ui->dog_open && progress(&ui->dog_anim, ui->now) >= 256);
    if (!covered) {
        kb_gfx_set_clip(g, 0, STRIP_H, KB_UI_W, TAB_Y - STRIP_H);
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
        draw_status_strip(ui, g, p);
        draw_tab_bar(ui, g, p);
    }

    if (ui->dog_open) {
        draw_dog_customizer(ui, g, p);
    }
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

static uint8_t row_count(const struct kb_ui *ui, uint8_t page)
{
    switch (page) {
    case KB_UI_LIGHTS: return 4;
    case KB_UI_SETTINGS: return KB_UI_SET_COUNT;
    case KB_UI_INBOX: {
        uint8_t n = 0;
        for (int i = 0; i < KB_UI_HISTORY; i++) {
            n = (uint8_t)(n + ui->history[i].used);
        }
        return n;
    }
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

static void open_dog_customizer(struct kb_ui *ui, bool on, uint32_t now)
{
    ui->dog_open = on;
    ui->editing = false;
    anim_start(&ui->dog_anim, now, CARD_IN_MS);
    ui->dirty = true;
}

static void step_dog_row(struct kb_ui *ui, uint8_t row, int dir)
{
    struct kb_ui_settings *s = &ui->set;
    switch (row % 5u) {
    case 0:
        s->dog_coat =
            (uint8_t)((s->dog_coat + KB_UI_DOG_COAT_COUNT + dir) % KB_UI_DOG_COAT_COUNT);
        break;
    case 1:
        s->dog_pattern =
            (uint8_t)((s->dog_pattern + KB_UI_DOG_PATTERN_COUNT + dir) % KB_UI_DOG_PATTERN_COUNT);
        break;
    case 2:
        s->dog_neck =
            (uint8_t)((s->dog_neck + KB_UI_DOG_NECK_COUNT + dir) % KB_UI_DOG_NECK_COUNT);
        break;
    case 3:
        s->dog_head =
            (uint8_t)((s->dog_head + KB_UI_DOG_HEAD_COUNT + dir) % KB_UI_DOG_HEAD_COUNT);
        break;
    default:
        s->dog_accent = (uint8_t)((s->dog_accent + KB_UI_HUE_COUNT + dir) % KB_UI_HUE_COUNT);
        break;
    }
    ui->changes |= KB_UI_CHANGED_DOG;
    ui->dirty = true;
}

static void shuffle_dog(struct kb_ui *ui)
{
    struct kb_ui_settings *s = &ui->set;
    s->dog_coat = (uint8_t)((s->dog_coat + 1u + (ui->now & 3u)) % KB_UI_DOG_COAT_COUNT);
    s->dog_pattern = (uint8_t)((s->dog_pattern + 2u) % KB_UI_DOG_PATTERN_COUNT);
    s->dog_neck = (uint8_t)(1u + ((s->dog_neck + 1u) % (KB_UI_DOG_NECK_COUNT - 1u)));
    s->dog_head = (uint8_t)((s->dog_head + 1u) % KB_UI_DOG_HEAD_COUNT);
    s->dog_accent = (uint8_t)((s->dog_accent + 2u) % KB_UI_HUE_COUNT);
    ui->changes |= KB_UI_CHANGED_DOG;
    ui->dirty = true;
}

static void step_light(struct kb_ui *ui, uint8_t row, int dir)
{
    struct kb_ui_settings *s = &ui->set;
    switch (row) {
    case 0:
        s->effect = (uint8_t)((s->effect + KB_UI_EFFECT_COUNT + dir) % KB_UI_EFFECT_COUNT);
        if (s->effect != 5) {
            ui->prev_effect = s->effect;
        }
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
        if (ui->swiping) {
            return; /* the finger has the paw */
        }
        ui->card_knob = true;
        uint8_t order[KB_AGENT_MAX_OPTIONS];
        int n = card_order(&ui->card, order);
        if (n > 0) {
            int pos = 0;
            for (int i = 0; i < n; i++) {
                if (order[i] == ui->card_sel) {
                    pos = i;
                }
            }
            select_option(ui, order[(pos + n + dir) % n]);
        }
        ui->holding = false;
        return;
    }
    if (ui->dog_open) {
        if (ui->editing) {
            for (int i = 0; i < (steps > 0 ? steps : -steps); i++) {
                step_dog_row(ui, ui->dog_row, dir);
            }
        } else {
            uint8_t prev = ui->dog_row;
            ui->dog_row = (uint8_t)((ui->dog_row + 5 + dir) % 5);
            ui->dog_row_prev = prev;
            anim_start(&ui->focus_anim, now_ms, FOCUS_MS);
            ui->dirty = true;
        }
        return;
    }
    knob_focus(ui, now_ms);
    uint8_t page = ui->page;
    uint8_t rows = row_count(ui, page);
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
        uint8_t first = (uint8_t)(dir > 0 ? 0 : MAX(0, row_count(ui, ui->page) - 1));
        ui->focus[ui->page] = first;
        ui->focus_prev = first;
        if (ui->page == KB_UI_SETTINGS || ui->page == KB_UI_INBOX) {
            ui->scroll_to[ui->page] = (int16_t)(dir > 0 ? 0 : max_scroll(ui, ui->page));
        }
        return;
    }
    set_focus(ui, page, (uint8_t)f);
    ui->dirty = true;
}

void kb_ui_key(struct kb_ui *ui, uint8_t key, uint32_t now_ms)
{
    ui->now = now_ms;
    if (ui->card_open && !ui->result) {
        ui->card_knob = true;
        switch (key) {
        case KB_UI_KEY_OK:
            if (option_needs_confirm(&ui->card, ui->card_sel) &&
                (int32_t)(ui->armed_until - now_ms) <= 0) {
                ui->armed_until = now_ms + ARM_MS; /* press again to allow */
                ui->dirty = true;
            } else {
                answer(ui, ui->card_sel);
            }
            break;
        case KB_UI_KEY_BACK:
            if (ui->details) {
                set_details(ui, false);
            } else if (ui->card.kind == KB_AGENT_APPROVE && ui->card.option_count > 1) {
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
    if (ui->dog_open) {
        switch (key) {
        case KB_UI_KEY_OK:
            ui->editing = !ui->editing;
            ui->dirty = true;
            break;
        case KB_UI_KEY_BACK:
            if (ui->editing) {
                ui->editing = false;
                ui->dirty = true;
            } else {
                open_dog_customizer(ui, false, now_ms);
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
        } else if (ui->page == KB_UI_SETTINGS && ui->focus[ui->page] == KB_UI_SET_DOG) {
            open_dog_customizer(ui, true, now_ms);
        } else if (ui->page == KB_UI_SETTINGS && !setting_is_stepper(ui->focus[ui->page])) {
            step_setting(ui, ui->focus[ui->page], 1);
            knob_focus(ui, now_ms);
        } else if (ui->page == KB_UI_LIGHTS || ui->page == KB_UI_SETTINGS) {
            set_editing(ui, !ui->editing);
            knob_focus(ui, now_ms);
        }
        break;
    case KB_UI_KEY_BACK:
        if (ui->editing) {
            set_editing(ui, false);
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
        if (!ui->details && inside(x, y, (int16_t)(KB_UI_W - M - 48), (int16_t)(L.sy + 4), 52, 34)) {
            return HIT(HIT_CARD_DEFER, 0);
        }
        if (L.track_y && inside(x, y, 0, (int16_t)(L.track_y - 6), KB_UI_W, TRACK_H + 12)) {
            return HIT(HIT_SWIPE, 0);
        }
        for (uint8_t i = 0; i < ui->card.option_count; i++) {
            if (L.track_y && (i == 0 || (ui->details && !option_is_deny(&ui->card, i)))) {
                continue;
            }
            if (inside(x, y, (int16_t)(L.opt_x[i] - 2), (int16_t)(L.opt_y[i] - 3),
                       (int16_t)(L.opt_w[i] + 4), (int16_t)(L.opt_h[i] + 6))) {
                return HIT(HIT_CARD_OPT, i);
            }
        }
        if (ui->details) {
            int16_t top, bottom;
            details_area(ui, &L, &top, &bottom);
            if (inside(x, y, 0, (int16_t)(L.sy + 4), 130, 52)) {
                return HIT(HIT_DETAILS_BACK, 0);
            }
            if (y >= top && y < bottom) {
                return HIT(HIT_CARD_BODY, 0);
            }
        } else if (y >= L.sy + 54 && y < L.opts_top - 4) {
            /* The question and its body: tap for details, swipe up for later */
            return HIT(HIT_CARD_BODY, 0);
        }
        return HIT(HIT_NONE, 0);
    }
    if (ui->dog_open) {
        if (inside(x, y, 8, 6, 80, 38)) {
            return HIT(HIT_DOG_BACK, 0);
        }
        if (inside(x, y, 176, 6, 56, 38)) {
            return HIT(HIT_DOG_SHUFFLE, 0);
        }
        if (y >= 140 && y < 174) {
            return HIT(HIT_DOG_COAT, CLAMP((x - M) / 36, 0, KB_UI_DOG_COAT_COUNT - 1));
        }
        for (int r = 0; r < 3; r++) {
            int16_t ry = (int16_t)(176 + r * 34);
            if (inside(x, y, M, ry, CW, 34)) {
                return HIT(x >= 158 ? HIT_DOG_NEXT : HIT_DOG_PREV, r + 1);
            }
        }
        if (y >= 278 && y < 316) {
            return HIT(HIT_DOG_ACCENT, CLAMP((x - M) / 36, 0, KB_UI_HUE_COUNT - 1));
        }
        return HIT(HIT_NONE, 0);
    }
    if (ui->toast_open && inside(x, y, 8, 8, 224, 64)) {
        return HIT(HIT_TOAST, 0);
    }
    if (y >= TAB_Y) {
        return HIT(HIT_TAB, MIN(3, x / 60));
    }
    if (ui->page == KB_UI_LIGHTS && inside(x, y, KB_UI_W - M - 48, TITLE_Y - 2, 52, 34)) {
        return HIT(HIT_LIGHTS_POWER, 0);
    }
    if (y < CONTENT_Y - 4) {
        return HIT(HIT_NONE, 0);
    }
    switch (ui->page) {
    case KB_UI_HOME:
        if (inside(x, y, M + 104, 62, 112, 88)) {
            return HIT(HIT_HOME_DOG, 0);
        }
        if (inside(x, y, M + 112, 160, 104, 58)) {
            return HIT(HIT_HOME_LIGHTS, 0);
        }
        break;
    case KB_UI_LIGHTS: {
        struct kb_rect e = lights_rect(0, 0);
        if (inside(x, y, e.x, e.y, 72, e.h)) {
            return HIT(HIT_EFFECT_PREV, 0);
        }
        if (inside(x, y, (int16_t)(e.x + e.w - 72), e.y, 72, e.h)) {
            return HIT(HIT_EFFECT_NEXT, 0);
        }
        for (int i = 0; i < 2; i++) {
            struct kb_rect r = lights_rect((uint8_t)(1 + i), 0);
            if (inside(x, y, 0, (int16_t)(r.y - 2), KB_UI_W, (int16_t)(r.h + 4))) {
                return HIT(HIT_SLIDER, i);
            }
        }
        for (int i = 0; i < KB_UI_HUE_COUNT; i++) {
            if (inside(x, y, (int16_t)(M + i * 36), 226, 36, 34)) {
                return HIT(HIT_HUE, i);
            }
        }
        break;
    }
    case KB_UI_SETTINGS:
        for (uint8_t i = 0; i < KB_UI_SET_COUNT; i++) {
            int ry = CONTENT_Y - ui->scroll[KB_UI_SETTINGS] + set_row_top(ui, i);
            int h = set_row_h(ui, i);
            if (y >= ry && y < ry + h) {
                if (y >= ry + ROW_H - 2) { /* the open stepper */
                    if (x < 120) {
                        return HIT(HIT_SETTING_DEC, i);
                    }
                    return HIT(HIT_SETTING_INC, i);
                }
                if (i == KB_UI_SET_THEME && x >= KB_UI_W - M - 112) {
                    return x < KB_UI_W - M - 56 ? HIT(HIT_THEME_CREAM, i) : HIT(HIT_THEME_DEN, i);
                }
                return HIT(HIT_SETTING, i);
            }
        }
        break;
    case KB_UI_INBOX:
        for (int i = 0; i < row_count(ui, KB_UI_INBOX); i++) {
            int ry = CONTENT_Y + 4 - ui->scroll[KB_UI_INBOX] + i * 58;
            if (inside(x, y, M, (int16_t)ry, CW, 52)) {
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
    int v = CLAMP((x - M - 6) * 100 / (CW - 12), 0, 100);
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
        if (option_needs_confirm(&ui->card, (uint8_t)i)) {
            break; /* risky: answered by the hold, in kb_ui_tick() */
        }
        select_option(ui, (uint8_t)i);
        answer(ui, (uint8_t)i);
        break;
    case HIT_CARD_BODY:
        if (!ui->details) {
            set_details(ui, true);
        }
        break;
    case HIT_CARD_DEFER: send_back(ui); break;
    case HIT_DETAILS_BACK: set_details(ui, false); break;
    case HIT_HOME_LIGHTS: kb_ui_show_page(ui, KB_UI_LIGHTS, now); break;
    case HIT_HOME_DOG: open_dog_customizer(ui, true, now); break;
    case HIT_DOG_BACK: open_dog_customizer(ui, false, now); break;
    case HIT_DOG_SHUFFLE: shuffle_dog(ui); break;
    case HIT_DOG_COAT:
        ui->set.dog_coat = (uint8_t)i;
        ui->dog_row = 0;
        ui->changes |= KB_UI_CHANGED_DOG;
        ui->dirty = true;
        break;
    case HIT_DOG_PREV:
        ui->dog_row = (uint8_t)i;
        step_dog_row(ui, (uint8_t)i, -1);
        break;
    case HIT_DOG_NEXT:
        ui->dog_row = (uint8_t)i;
        step_dog_row(ui, (uint8_t)i, 1);
        break;
    case HIT_DOG_ACCENT:
        ui->set.dog_accent = (uint8_t)i;
        ui->dog_row = 4;
        ui->changes |= KB_UI_CHANGED_DOG;
        ui->dirty = true;
        break;
    case HIT_EFFECT_PREV: step_light(ui, 0, -1); set_focus(ui, KB_UI_LIGHTS, 0); break;
    case HIT_EFFECT_NEXT: step_light(ui, 0, 1); set_focus(ui, KB_UI_LIGHTS, 0); break;
    case HIT_LIGHTS_POWER:
        if (ui->set.effect != 5) {
            ui->prev_effect = ui->set.effect;
            ui->set.effect = 5;
        } else {
            ui->set.effect = ui->prev_effect < 5 ? ui->prev_effect : 2;
        }
        ui->changes |= KB_UI_CHANGED_LIGHTS;
        ui->dirty = true;
        break;
    case HIT_HUE:
        ui->set.hue = (uint8_t)i;
        set_focus(ui, KB_UI_LIGHTS, 3);
        ui->changes |= KB_UI_CHANGED_LIGHTS;
        ui->dirty = true;
        break;
    case HIT_SETTING:
        if ((uint8_t)i == KB_UI_SET_DOG) {
            set_focus(ui, KB_UI_SETTINGS, (uint8_t)i);
            open_dog_customizer(ui, true, now);
            break;
        }
        if (!setting_is_stepper((uint8_t)i)) {
            step_setting(ui, (uint8_t)i, 1);
            set_focus(ui, KB_UI_SETTINGS, (uint8_t)i);
            set_editing(ui, false);
        } else {
            bool same = ui->focus[KB_UI_SETTINGS] == i && ui->editing;
            if (ui->editing && !same) {
                ui->editing = false; /* close the other row at once */
            }
            set_focus(ui, KB_UI_SETTINGS, (uint8_t)i);
            set_editing(ui, !same);
        }
        knob_focus(ui, now);
        break;
    case HIT_THEME_CREAM:
    case HIT_THEME_DEN:
        if ((ui->set.theme == KB_UI_THEME_DEN) != (kind == HIT_THEME_DEN)) {
            step_setting(ui, KB_UI_SET_THEME, 1);
        }
        set_focus(ui, KB_UI_SETTINGS, KB_UI_SET_THEME);
        set_editing(ui, false);
        break;
    case HIT_SETTING_DEC: step_setting(ui, (uint8_t)i, -1); knob_focus(ui, now); break;
    case HIT_SETTING_INC: step_setting(ui, (uint8_t)i, 1); knob_focus(ui, now); break;
    case HIT_TOAST:
        ui->toast_open = false;
        kb_ui_show_page(ui, KB_UI_INBOX, now);
        break;
    case HIT_INBOX_ROW: {
        set_focus(ui, KB_UI_INBOX, (uint8_t)i);
        /* A request put off for later opens again. */
        const struct kb_ui_history *h = &ui->history[i];
        if (h->used && h->outcome == 0 && h->kind != KB_AGENT_NOTIFY &&
            kb_agent_snooze(ui->agent, h->id, false) == 0) {
            ui->reopen = true;
            ui->reopen_id = h->id;
            sync_agent(ui);
        }
        ui->dirty = true;
        break;
    }
    default: break;
    }
}

void kb_ui_touch(struct kb_ui *ui, bool down, int16_t x, int16_t y, uint32_t now_ms)
{
    ui->now = now_ms;
    x = (int16_t)CLAMP(x, 0, KB_UI_W - 1);
    y = (int16_t)CLAMP(y, 0, KB_UI_H - 1);
    bool list_page = !ui->card_open && !ui->dog_open &&
                     (ui->page == KB_UI_SETTINGS || ui->page == KB_UI_INBOX);

    if (down && !ui->touching) {
        ui->touching = true;
        ui->scrolling = false;
        ui->touch_x0 = ui->touch_x = x;
        ui->touch_y0 = ui->touch_y = y;
        ui->touch_t0 = now_ms;
        ui->touch_scroll0 = ui->scroll[ui->page];
        ui->press_target = hit_test(ui, x, y);
        anim_start(&ui->press_anim, now_ms, PRESS_MS);
        if (HIT_KIND(ui->press_target) == HIT_SLIDER) {
            slider_set(ui, HIT_INDEX(ui->press_target), x);
            set_focus(ui, KB_UI_LIGHTS, (uint8_t)(1 + HIT_INDEX(ui->press_target)));
        }
        if (HIT_KIND(ui->press_target) == HIT_CARD_OPT &&
            option_needs_confirm(&ui->card, (uint8_t)HIT_INDEX(ui->press_target))) {
            select_option(ui, (uint8_t)HIT_INDEX(ui->press_target));
            ui->holding = true;
            anim_start(&ui->hold_anim, now_ms, HOLD_MS);
        }
        ui->dirty = true;
        return;
    }
    if (down) {
        if (HIT_KIND(ui->press_target) == HIT_SLIDER) {
            slider_set(ui, HIT_INDEX(ui->press_target), x);
        } else if (HIT_KIND(ui->press_target) == HIT_SWIPE && ui->card_open && !ui->result) {
            int ddx = x - ui->touch_x0;
            if (!ui->swiping && (ddx > 6 || ddx < -6)) {
                ui->swipe_start = (int16_t)thumb_dx(ui); /* before swiping is set */
                ui->swiping = true;
                ui->armed_until = now_ms;
            }
            if (ui->swiping) {
                ui->swipe_dx = (int16_t)CLAMP(ui->swipe_start + ddx, 0, SWIPE_MAX);
                if (option_needs_confirm(&ui->card, 0)) {
                    /* Risky: rest the paw at the Allow end and hold it there. */
                    if (!ui->holding && ui->swipe_dx >= SWIPE_END) {
                        ui->holding = true;
                        anim_start(&ui->hold_anim, now_ms, HOLD_MS);
                    } else if (ui->holding && ui->swipe_dx < SWIPE_END - 8) {
                        ui->holding = false;
                    }
                }
                ui->dirty = true;
            }
        } else if (HIT_KIND(ui->press_target) == HIT_CARD_BODY && ui->card_open && !ui->result) {
            int ddy = y - ui->touch_y0, ddx = x - ui->touch_x0;
            if (ui->details) { /* the details scroll */
                if (!ui->scrolling && (ddy > 8 || ddy < -8)) {
                    ui->scrolling = true;
                    ui->details_scroll0 = ui->details_scroll;
                }
                if (ui->scrolling) {
                    struct card_layout L;
                    card_layout(ui, &L, sheet_y_now(ui));
                    ui->details_scroll = (int16_t)CLAMP(ui->details_scroll0 - ddy, 0,
                                                        details_max_scroll(ui, &L));
                    ui->dirty = true;
                }
            } else {
                if (!ui->lifting && ddy < -10 && ddy * ddy > ddx * ddx) {
                    ui->lifting = true;
                }
                if (ui->lifting) {
                    ui->lift_dy = (int16_t)MIN(0, ddy);
                    ui->dirty = true;
                }
            }
        } else if (list_page) {
            int ddy = y - ui->touch_y0, ddx = x - ui->touch_x0;
            if (!ui->scrolling && (ddy > 8 || ddy < -8) && (ddy * ddy > ddx * ddx)) {
                ui->scrolling = true;
                ui->press_target = -1;
            }
            if (ui->scrolling) {
                int s = CLAMP(ui->touch_scroll0 - ddy, 0, max_scroll(ui, ui->page));
                ui->scroll[ui->page] = ui->scroll_to[ui->page] = (int16_t)s;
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
    if (HIT_KIND(target) == HIT_CARD_BODY && ui->card_open && !ui->result && ui->lifting) {
        ui->lifting = false;
        ui->dirty = true;
        if (ui->lift_dy <= -LIFT_GO) {
            ui->lift_from = ui->lift_dy;
            ui->lift_dy = 0;
            ignore_card(ui);
        } else { /* not far enough: back down */
            ui->lift_from = ui->lift_dy;
            ui->lift_dy = 0;
            anim_start(&ui->lift_anim, now_ms, LIFT_MS);
        }
        return;
    }
    if (HIT_KIND(target) == HIT_SWIPE && ui->card_open && !ui->result) {
        ui->dirty = true;
        if (!ui->swiping) { /* a tap: the paw wiggles to show it slides */
            anim_start(&ui->nudge_anim, now_ms, NUDGE_MS);
            return;
        }
        int d = ui->swipe_dx;
        ui->holding = false;
        if (d >= SWIPE_END && !option_needs_confirm(&ui->card, 0)) {
            answer(ui, 0);
        } else { /* not far enough or released before hold finished: spring back left */
            ui->swiping = false;
            ui->swipe_done = false;
            ui->swipe_from = (int16_t)d;
            ui->swipe_dx = 0;
            anim_start(&ui->swipe_anim, now_ms, SPRING_MS);
        }
        return;
    }
    if (ui->holding) { /* a released hold doesn't answer; focus goes back to Deny */
        ui->holding = false;
        if (ui->card_open && !ui->result) {
            select_option(ui, ui->card_sel_prev);
        }
    }
    ui->dirty = true;
    if (ui->scrolling) {
        ui->scrolling = false;
        return;
    }
    if (!ui->card_open && !ui->dog_open && (mdx > 50 || mdx < -50) && (mdy < 40 && mdy > -40) &&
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
