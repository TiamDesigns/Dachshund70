/* The renderer (kb/gfx.h) and the screen UI (kb/ui.h). */
#include "kb/gfx.h"
#include "kb/screen.h"
#include "kb/ui.h"
#include "kb/ui_assets.h"
#include "kb_test.h"

#include <string.h>

/* The vertical centre of a Settings row. */
#define CONTENT_ROW(i) kb_ui_settings_row_y(&ui, (i))

static uint16_t screen[KB_UI_W * KB_UI_H];
static uint16_t band[KB_UI_W * 40];

static void test_gfx_basics(void)
{
    KB_CHECK_EQ(kb_gfx_rgb565(0xFFFFFF), 0xFFFF);
    KB_CHECK_EQ(kb_gfx_rgb565(0xFF0000), 0xF800);
    KB_CHECK_EQ(kb_gfx_mix(0x000000, 0xFFFFFF, 255), 0xFFFFFF);
    KB_CHECK_EQ(kb_gfx_mix(0x102030, 0x102030, 77), 0x102030);
    KB_CHECK_EQ(kb_gfx_isqrt(0), 0);
    KB_CHECK_EQ(kb_gfx_isqrt(99), 9);
    KB_CHECK_EQ(kb_gfx_isqrt(100), 10);
    KB_CHECK_EQ(kb_gfx_isqrt(0xFFFFFFFFu), 65535);

    struct kb_gfx g;
    kb_gfx_band(&g, screen, KB_UI_W, 0, KB_UI_H);
    kb_gfx_clear(&g, 0x000000);
    kb_gfx_round_rect(&g, 10, 10, 40, 40, 10, 0xFFFFFF, 255);
    KB_CHECK_EQ(screen[30 * KB_UI_W + 30], 0xFFFF); /* inside */
    KB_CHECK_EQ(screen[10 * KB_UI_W + 10], 0x0000); /* the rounded-off corner */
    KB_CHECK_EQ(screen[9 * KB_UI_W + 30], 0x0000);  /* outside */
    uint16_t edge = screen[12 * KB_UI_W + 13];      /* anti-aliased */
    KB_CHECK(edge != 0 && edge != 0xFFFF);

    /* Drawing outside the band and off-screen is clipped, never written. */
    kb_gfx_band(&g, band, KB_UI_W, 100, 40);
    memset(band, 0, sizeof(band));
    kb_gfx_fill(&g, -50, 50, 400, 40, 0xFFFFFF, 255);    /* above the band */
    kb_gfx_fill(&g, -50, 140, 400, 400, 0xFFFFFF, 255);  /* below */
    kb_gfx_round_rect(&g, 200, 90, 100, 30, 8, 0xFFFFFF, 255); /* partly off the right */
    KB_CHECK_EQ(band[0], 0);
    KB_CHECK_EQ(band[5 * KB_UI_W + 239], 0xFFFF);
    kb_gfx_text(&g, &kb_font_title, -30, 95, "Clipped text", SIZE_MAX, 0xFFFFFF, 255);
    kb_gfx_image(&g, &kb_icon_av_claude_40, 180, 120, 0, 255);
    static const uint32_t pal[16] = {0, 0xFFC27A4Au, 0xFF8E5432u, 0xFFE3B585u, 0xFF2A1A10u};
    kb_gfx_image_pal(&g, &kb_icon_dog_120, 180, 120, pal, false, 255);
}

static void test_text_measure_and_wrap(void)
{
    int16_t w = kb_gfx_text_width(&kb_font_body, "Allow", SIZE_MAX);
    KB_CHECK(w > 20 && w < 60);
    KB_CHECK_EQ(kb_gfx_text_width(&kb_font_body, "Allow", 2),
                kb_gfx_text_width(&kb_font_body, "Al", SIZE_MAX));
    /* Characters outside the font measure as '?'. */
    KB_CHECK_EQ(kb_gfx_text_width(&kb_font_body, "\x01", SIZE_MAX),
                kb_gfx_text_width(&kb_font_body, "?", SIZE_MAX));

    const char *next;
    const char *s = "one two three";
    int16_t two_words = kb_gfx_text_width(&kb_font_body, "one two", SIZE_MAX);
    KB_CHECK_EQ(kb_gfx_wrap(&kb_font_body, s, (int16_t)(two_words + 2), &next), 7);
    KB_CHECK(strcmp(next, "three") == 0);
    KB_CHECK_EQ(kb_gfx_wrap_count(&kb_font_body, s, (int16_t)(two_words + 2)), 2);
    KB_CHECK_EQ(kb_gfx_wrap_count(&kb_font_body, "a\nb\nc", 200), 3);
    /* A word longer than the line breaks mid-word. */
    KB_CHECK_EQ(kb_gfx_wrap_count(&kb_font_mono, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", 100), 4);
    KB_CHECK_EQ(kb_gfx_wrap_count(&kb_font_body, "", 100), 0);
}

static struct kb_agent agent;
static struct kb_ui ui;

static void card(uint16_t id, uint8_t kind, uint8_t options, uint32_t now, uint16_t timeout)
{
    static const char *const opts[] = {"Allow", "Always", "Deny", "Four"};
    KB_CHECK_EQ(kb_agent_begin(&agent, id, KB_AGENT_SRC_CLAUDE, kind, KB_AGENT_FLAG_MONO, timeout,
                               options, 0),
                0);
    kb_agent_text(&agent, id, KB_AGENT_FIELD_TITLE, 0, (const uint8_t *)"Run?", 4);
    kb_agent_text(&agent, id, KB_AGENT_FIELD_BODY, 0, (const uint8_t *)"rm -rf build", 12);
    for (uint8_t i = 0; i < options; i++) {
        kb_agent_text(&agent, id, (uint8_t)(KB_AGENT_FIELD_OPTION0 + i), 0,
                      (const uint8_t *)opts[i], strlen(opts[i]));
    }
    KB_CHECK_EQ(kb_agent_show(&agent, id, now), 0);
}

/* Run the UI for ms milliseconds, drawing every frame in bands. */
static void run(uint32_t *now, uint32_t ms)
{
    for (uint32_t end = *now + ms; *now < end; *now += 10) {
        kb_agent_tick(&agent, *now);
        if (kb_ui_tick(&ui, *now)) {
            for (int16_t y = 0; y < KB_UI_H; y = (int16_t)(y + 40)) {
                struct kb_gfx g;
                kb_gfx_band(&g, band, KB_UI_W, y, 40);
                kb_ui_draw(&ui, &g);
            }
        }
    }
}

static void tap(uint32_t *now, int16_t x, int16_t y)
{
    kb_ui_touch(&ui, true, x, y, *now);
    run(now, 80);
    kb_ui_touch(&ui, false, x, y, *now);
    run(now, 20);
}

/* Drag along the swipe track from x0 to x1, wait hold_ms there, let go. */
static void swipe(uint32_t *now, int16_t x0, int16_t x1, uint32_t hold_ms)
{
    const int16_t y = 280; /* the middle of the track */
    kb_ui_touch(&ui, true, x0, y, *now);
    run(now, 20);
    for (int i = 1; i <= 8; i++) {
        kb_ui_touch(&ui, true, (int16_t)(x0 + (x1 - x0) * i / 8), y, *now);
        run(now, 20);
    }
    run(now, hold_ms);
    kb_ui_touch(&ui, false, x1, y, *now);
    run(now, 20);
}

static void setup(uint32_t *now)
{
    kb_agent_init(&agent);
    kb_ui_init(&ui, &agent, 0);
    *now = 0;
    run(now, 100);
}

static void test_approve_by_touch(void)
{
    uint32_t now;
    uint8_t choice;
    setup(&now);
    card(1, KB_AGENT_APPROVE, 2, now, 60);
    run(&now, 500);
    KB_CHECK(ui.card_open);
    KB_CHECK(kb_ui_wants_knob(&ui, now));
    /* Routine approvals answer with a direct tap on Allow (176, 282). */
    tap(&now, 176, 282);
    KB_CHECK_EQ(kb_agent_poll(&agent, 1, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 0);
    KB_CHECK_EQ(ui.result, 1);
    run(&now, 1500);
    KB_CHECK(!ui.card_open);
    KB_CHECK(ui.history[0].used);
    KB_CHECK_EQ(ui.history[0].outcome, 1);
}

static void test_approve_by_knob_and_keys(void)
{
    uint32_t now;
    uint8_t choice;
    setup(&now);
    card(2, KB_AGENT_APPROVE, 3, now, 60);
    run(&now, 500);
    kb_ui_knob(&ui, 1, now);
    KB_CHECK_EQ(ui.card_sel, 1);
    kb_ui_knob(&ui, 2, now); /* wraps */
    KB_CHECK_EQ(ui.card_sel, 2);
    kb_ui_knob(&ui, 1, now);
    KB_CHECK_EQ(ui.card_sel, 0);
    kb_ui_key(&ui, KB_UI_KEY_NEXT, now);
    kb_ui_key(&ui, KB_UI_KEY_OK, now);
    KB_CHECK_EQ(kb_agent_poll(&agent, 2, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 1);
    run(&now, 1500);

    /* UI_BACK denies (the last option). */
    card(3, KB_AGENT_APPROVE, 2, now, 60);
    run(&now, 500);
    kb_ui_key(&ui, KB_UI_KEY_BACK, now);
    KB_CHECK_EQ(kb_agent_poll(&agent, 3, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 1);
    KB_CHECK_EQ(ui.result, 2);
    run(&now, 1500);

    /* On a question, UI_BACK sends it back to the computer. */
    card(4, KB_AGENT_CHOICE, 3, now, 60);
    run(&now, 500);
    kb_ui_key(&ui, KB_UI_KEY_BACK, now);
    KB_CHECK_EQ(kb_agent_poll(&agent, 4, &choice), KB_AGENT_STATE_DISMISSED);
}

static void test_expiry_and_cancel_close_the_card(void)
{
    uint32_t now;
    uint8_t choice;
    setup(&now);
    card(5, KB_AGENT_APPROVE, 2, now, 2);
    run(&now, 2500);
    KB_CHECK_EQ(ui.result, 4);
    run(&now, 1500);
    KB_CHECK(!ui.card_open);
    KB_CHECK_EQ(kb_agent_poll(&agent, 5, &choice), KB_AGENT_STATE_EXPIRED);

    card(6, KB_AGENT_APPROVE, 2, now, 60);
    run(&now, 300);
    KB_CHECK(ui.card_open);
    kb_agent_cancel(&agent, 6);
    run(&now, 600);
    KB_CHECK(!ui.card_open);

    /* Queued cards come one after another. */
    card(7, KB_AGENT_APPROVE, 2, now, 60);
    card(8, KB_AGENT_CHOICE, 3, now + 1, 60);
    run(&now, 400);
    KB_CHECK_EQ(ui.card.id, 7);
    kb_ui_key(&ui, KB_UI_KEY_OK, now);
    run(&now, 2200);
    KB_CHECK(ui.card_open);
    KB_CHECK_EQ(ui.card.id, 8);
    /* Tapping an option of a question answers it. */
    tap(&now, 120, 270);
    KB_CHECK_EQ(kb_agent_poll(&agent, 8, &choice), KB_AGENT_STATE_ANSWERED);
}

static void test_risky_needs_a_hold_or_two_presses(void)
{
    uint32_t now;
    uint8_t choice;
    setup(&now);
    KB_CHECK_EQ(kb_agent_begin(&agent, 20, KB_AGENT_SRC_CODEX, KB_AGENT_APPROVE,
                               KB_AGENT_FLAG_MONO | KB_AGENT_FLAG_DANGER, 60, 2, 1),
                0);
    kb_agent_text(&agent, 20, KB_AGENT_FIELD_TITLE, 0, (const uint8_t *)"Run?", 4);
    kb_agent_text(&agent, 20, KB_AGENT_FIELD_OPTION0, 0, (const uint8_t *)"Allow", 5);
    kb_agent_text(&agent, 20, KB_AGENT_FIELD_OPTION0 + 1, 0, (const uint8_t *)"Deny", 4);
    KB_CHECK_EQ(kb_agent_show(&agent, 20, now), 0);
    run(&now, 600);
    KB_CHECK_EQ(ui.card_sel, 1); /* starts on Deny */

    /* Left-to-right slide on risky track: releasing early or short drag does nothing. */
    swipe(&now, 34, 100, 0);
    KB_CHECK_EQ(kb_agent_poll(&agent, 20, &choice), KB_AGENT_STATE_WAITING);
    swipe(&now, 34, 208, 0);
    KB_CHECK_EQ(kb_agent_poll(&agent, 20, &choice), KB_AGENT_STATE_WAITING);
    KB_CHECK_EQ(ui.card_sel, 1);
    run(&now, 400);

    /* OK on Allow arms it; a second OK allows. */
    kb_ui_knob(&ui, 1, now);
    KB_CHECK_EQ(ui.card_sel, 0);
    kb_ui_key(&ui, KB_UI_KEY_OK, now);
    KB_CHECK_EQ(kb_agent_poll(&agent, 20, &choice), KB_AGENT_STATE_WAITING);
    run(&now, 3200); /* the arming runs out */
    kb_ui_key(&ui, KB_UI_KEY_OK, now);
    KB_CHECK_EQ(kb_agent_poll(&agent, 20, &choice), KB_AGENT_STATE_WAITING);
    kb_ui_key(&ui, KB_UI_KEY_OK, now);
    KB_CHECK_EQ(kb_agent_poll(&agent, 20, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 0);
    run(&now, 1800);
    KB_CHECK(!ui.card_open);

    /* Sliding right (left-to-right guardrail) and holding at the end allows. */
    KB_CHECK_EQ(kb_agent_begin(&agent, 21, KB_AGENT_SRC_CODEX, KB_AGENT_APPROVE,
                               KB_AGENT_FLAG_DANGER, 60, 2, 1),
                0);
    kb_agent_text(&agent, 21, KB_AGENT_FIELD_TITLE, 0, (const uint8_t *)"Push?", 5);
    kb_agent_text(&agent, 21, KB_AGENT_FIELD_OPTION0, 0, (const uint8_t *)"Allow", 5);
    kb_agent_text(&agent, 21, KB_AGENT_FIELD_OPTION0 + 1, 0, (const uint8_t *)"Deny", 4);
    KB_CHECK_EQ(kb_agent_show(&agent, 21, now), 0);
    run(&now, 600);
    swipe(&now, 34, 208, 500);
    KB_CHECK_EQ(kb_agent_poll(&agent, 21, &choice), KB_AGENT_STATE_WAITING);
    run(&now, 600);
    swipe(&now, 34, 208, 900);
    KB_CHECK_EQ(kb_agent_poll(&agent, 21, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 0);
    run(&now, 1800);
    KB_CHECK(!ui.card_open);

    /* Deny on a risky card is an immediate full-width button above the track. */
    KB_CHECK_EQ(kb_agent_begin(&agent, 22, KB_AGENT_SRC_CODEX, KB_AGENT_APPROVE,
                               KB_AGENT_FLAG_DANGER, 60, 2, 1),
                0);
    kb_agent_text(&agent, 22, KB_AGENT_FIELD_TITLE, 0, (const uint8_t *)"Delete?", 7);
    kb_agent_text(&agent, 22, KB_AGENT_FIELD_OPTION0, 0, (const uint8_t *)"Allow", 5);
    kb_agent_text(&agent, 22, KB_AGENT_FIELD_OPTION0 + 1, 0, (const uint8_t *)"Deny", 4);
    KB_CHECK_EQ(kb_agent_show(&agent, 22, now), 0);
    run(&now, 600);
    tap(&now, 120, 222);
    KB_CHECK_EQ(kb_agent_poll(&agent, 22, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 1);
    run(&now, 1800);
    KB_CHECK(!ui.card_open);
}

static void drag(uint32_t *now, int16_t x0, int16_t y0, int16_t x1, int16_t y1)
{
    kb_ui_touch(&ui, true, x0, y0, *now);
    run(now, 20);
    for (int i = 1; i <= 8; i++) {
        kb_ui_touch(&ui, true, (int16_t)(x0 + (x1 - x0) * i / 8), (int16_t)(y0 + (y1 - y0) * i / 8),
                    *now);
        run(now, 20);
    }
    kb_ui_touch(&ui, false, x1, y1, *now);
    run(now, 20);
}

static void test_details_and_later(void)
{
    uint32_t now;
    uint8_t choice;
    setup(&now);
    card(40, KB_AGENT_APPROVE, 2, now, 60);
    run(&now, 600);
    /* A tap on the question opens the details; Back closes them. */
    tap(&now, 120, 120);
    KB_CHECK(ui.details);
    KB_CHECK_EQ(kb_agent_poll(&agent, 40, &choice), KB_AGENT_STATE_WAITING);
    tap(&now, 50, 30);
    KB_CHECK(!ui.details);
    run(&now, 300);
    /* A short swipe up springs back; a long one puts the card off for later. */
    drag(&now, 120, 160, 120, 130);
    run(&now, 400);
    KB_CHECK(ui.card_open);
    drag(&now, 120, 200, 120, 60);
    run(&now, 400);
    KB_CHECK(!ui.card_open);
    KB_CHECK_EQ(kb_agent_poll(&agent, 40, &choice), KB_AGENT_STATE_WAITING);
    KB_CHECK_EQ(ui.history[0].id, 40);
    KB_CHECK_EQ(ui.history[0].outcome, 0);
    KB_CHECK(ui.unread > 0);
    /* The Inbox row opens it again, and it can be answered. */
    kb_ui_show_page(&ui, KB_UI_INBOX, now);
    run(&now, 400);
    tap(&now, 120, 90);
    run(&now, 600);
    KB_CHECK(ui.card_open);
    KB_CHECK_EQ(ui.card.id, 40);
    tap(&now, 176, 282);
    KB_CHECK_EQ(kb_agent_poll(&agent, 40, &choice), KB_AGENT_STATE_ANSWERED);
    run(&now, 1800);
    KB_CHECK_EQ(ui.history[0].outcome, 1);
    KB_CHECK(!ui.history[1].used || ui.history[1].id != 40); /* no second row */

    /* Put off and then timed out: the row says so. */
    card(41, KB_AGENT_APPROVE, 2, now, 5);
    run(&now, 600);
    drag(&now, 120, 200, 120, 60);
    run(&now, 6000);
    KB_CHECK_EQ(ui.history[0].id, 41);
    KB_CHECK_EQ(ui.history[0].outcome, 4);
}

static void test_routine_deny_and_defer_by_touch(void)
{
    uint32_t now;
    uint8_t choice;
    setup(&now);
    card(30, KB_AGENT_APPROVE, 3, now, 60); /* Allow, Always, Deny */
    run(&now, 600);
    tap(&now, 64, 282); /* Deny button on bottom-left */
    KB_CHECK_EQ(kb_agent_poll(&agent, 30, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 2);
    KB_CHECK_EQ(ui.result, 2);
    run(&now, 1800);
    KB_CHECK(!ui.card_open);
    KB_CHECK_EQ(ui.history[0].outcome, 2);

    /* Tapping the top-right PC defer button sends the card to the computer. */
    card(31, KB_AGENT_CHOICE, 2, now, 60);
    run(&now, 600);
    tap(&now, 210, 24);
    KB_CHECK_EQ(kb_agent_poll(&agent, 31, &choice), KB_AGENT_STATE_DISMISSED);
    KB_CHECK_EQ(ui.result, 3);
    run(&now, 1800);
    KB_CHECK(!ui.card_open);
}

static void test_settings_stepper(void)
{
    uint32_t now;
    setup(&now);
    kb_ui_show_page(&ui, KB_UI_SETTINGS, now);
    run(&now, 400);
    int16_t y = CONTENT_ROW(KB_UI_SET_TAPPING);
    tap(&now, 100, y);
    KB_CHECK(ui.editing);
    run(&now, 300);
    tap(&now, 200, (int16_t)(y + 40)); /* + under the row */
    KB_CHECK_EQ(ui.set.tapping_term_ms, 210);
    tap(&now, 40, (int16_t)(y + 40));
    tap(&now, 40, (int16_t)(y + 40));
    KB_CHECK_EQ(ui.set.tapping_term_ms, 190);
    tap(&now, 100, y); /* closes */
    KB_CHECK(!ui.editing);
    /* The theme's segmented control picks a side. */
    kb_ui_knob(&ui, 1, now);
    for (int i = 0; i < 8 && ui.focus[KB_UI_SETTINGS] != KB_UI_SET_THEME; i++) {
        kb_ui_knob(&ui, 1, now);
    }
    run(&now, 600);
    tap(&now, 200, CONTENT_ROW(KB_UI_SET_THEME));
    KB_CHECK_EQ(ui.set.theme, KB_UI_THEME_DEN);
    tap(&now, 200, CONTENT_ROW(KB_UI_SET_THEME));
    KB_CHECK_EQ(ui.set.theme, KB_UI_THEME_DEN);
    tap(&now, 150, CONTENT_ROW(KB_UI_SET_THEME));
    KB_CHECK_EQ(ui.set.theme, KB_UI_THEME_CREAM);
}

static void test_notifications(void)
{
    uint32_t now;
    setup(&now);
    KB_CHECK_EQ(kb_agent_begin(&agent, 9, KB_AGENT_SRC_CODEX, KB_AGENT_NOTIFY, 0, 6, 0, 0), 0);
    kb_agent_text(&agent, 9, KB_AGENT_FIELD_TITLE, 0, (const uint8_t *)"Done", 4);
    KB_CHECK_EQ(kb_agent_show(&agent, 9, now), 0);
    run(&now, 200);
    KB_CHECK(ui.toast_open);
    KB_CHECK_EQ(ui.unread, 1);
    KB_CHECK(!ui.card_open);
    KB_CHECK_EQ(ui.history[0].kind, KB_AGENT_NOTIFY);
    /* Tapping the toast opens the inbox. */
    tap(&now, 120, 40);
    KB_CHECK_EQ(ui.page, KB_UI_INBOX);
    KB_CHECK_EQ(ui.unread, 0);
    run(&now, 6000);
    KB_CHECK(!ui.toast_open);
}

static void test_tabs_settings_and_lights(void)
{
    uint32_t now;
    setup(&now);
    tap(&now, 150, 300); /* Settings tab */
    KB_CHECK_EQ(ui.page, KB_UI_SETTINGS);
    run(&now, 400);

    /* Tap NKRO's row: a toggle flips at once. */
    KB_CHECK(ui.set.nkro);
    tap(&now, 100, CONTENT_ROW(KB_UI_SET_NKRO));
    KB_CHECK(!ui.set.nkro);
    KB_CHECK_EQ(kb_ui_take_changes(&ui), KB_UI_CHANGED_SETTINGS);
    KB_CHECK_EQ(kb_ui_take_changes(&ui), 0);

    /* Tap Debounce to edit, then the knob changes it, within limits. */
    tap(&now, 60, CONTENT_ROW(KB_UI_SET_DEBOUNCE));
    KB_CHECK(ui.editing);
    kb_ui_knob(&ui, 3, now);
    KB_CHECK_EQ(ui.set.debounce_ms, 8);
    kb_ui_knob(&ui, -40, now);
    KB_CHECK_EQ(ui.set.debounce_ms, 1);
    char v[16];
    kb_ui_setting_text(&ui, KB_UI_SET_DEBOUNCE, v, sizeof(v));
    KB_CHECK(strcmp(v, "1 ms") == 0);
    kb_ui_key(&ui, KB_UI_KEY_BACK, now);
    KB_CHECK(!ui.editing);

    /* Scroll the list up to reach the rest. */
    kb_ui_touch(&ui, true, 120, 240, now);
    run(&now, 20);
    kb_ui_touch(&ui, true, 120, 160, now);
    run(&now, 20);
    kb_ui_touch(&ui, true, 120, 40, now);
    run(&now, 20);
    kb_ui_touch(&ui, false, 120, 40, now);
    run(&now, 300);
    KB_CHECK(ui.scroll[KB_UI_SETTINGS] > 0);
    KB_CHECK(kb_ui_settings_row_y(&ui, KB_UI_SET_AGENT) < 260);

    /* Turning AI cards off on the screen switches the agent off. */
    tap(&now, 100, CONTENT_ROW(KB_UI_SET_AGENT));
    KB_CHECK(!ui.set.agent_cards);
    KB_CHECK(!agent.enabled);
    KB_CHECK(kb_ui_take_changes(&ui) & KB_UI_CHANGED_AGENT);

    /* Theme */
    tap(&now, 60, CONTENT_ROW(KB_UI_SET_THEME));
    KB_CHECK_EQ(ui.set.theme, KB_UI_THEME_DEN);
    run(&now, 200);

    /* Swipe to Lights, then use the effect arrows and a swatch. */
    kb_ui_touch(&ui, true, 40, 150, now);
    run(&now, 50);
    kb_ui_touch(&ui, true, 120, 150, now);
    kb_ui_touch(&ui, false, 140, 150, now);
    KB_CHECK_EQ(ui.page, KB_UI_LIGHTS);
    run(&now, 400);
    uint8_t effect = ui.set.effect;
    tap(&now, 215, 127);
    uint8_t on_effect = ui.set.effect;
    KB_CHECK_EQ(on_effect, (effect + 1) % KB_UI_EFFECT_COUNT);
    tap(&now, 30 + 36 * 4, 240);
    KB_CHECK_EQ(ui.set.hue, 4);
    KB_CHECK(kb_ui_take_changes(&ui) & KB_UI_CHANGED_LIGHTS);
    /* Master Lights Power toggle switches off (5) and restores previous effect. */
    tap(&now, 206, 40);
    KB_CHECK_EQ(ui.set.effect, 5);
    KB_CHECK(kb_ui_take_changes(&ui) & KB_UI_CHANGED_LIGHTS);
    tap(&now, 206, 40);
    KB_CHECK_EQ(ui.set.effect, on_effect);
    run(&now, 300);

    /* UI_NEXT switches tabs; the knob takes over after UI_OK. */
    kb_ui_key(&ui, KB_UI_KEY_NEXT, now);
    KB_CHECK_EQ(ui.page, KB_UI_SETTINGS);
    KB_CHECK(kb_ui_wants_knob(&ui, now)); /* still focused from the taps */
    kb_ui_key(&ui, KB_UI_KEY_BACK, now);
    KB_CHECK(!kb_ui_wants_knob(&ui, now));
    kb_ui_key(&ui, KB_UI_KEY_OK, now);
    KB_CHECK(kb_ui_wants_knob(&ui, now));
    run(&now, 9000);
    KB_CHECK(!kb_ui_wants_knob(&ui, now));
}

static void test_splash_and_idle(void)
{
    uint32_t now;
    setup(&now);
    kb_ui_splash(&ui, 1000, now);
    KB_CHECK(kb_ui_tick(&ui, now + 10));
    KB_CHECK(kb_ui_tick(&ui, now + 500));
    run(&now, 1200);
    /* Nothing changes on the home page: no redraws. */
    KB_CHECK(!kb_ui_tick(&ui, now + 10));
    ui.status.wpm = 42;
    kb_ui_invalidate(&ui);
    KB_CHECK(kb_ui_tick(&ui, now + 20));
    KB_CHECK_EQ(strcmp(kb_ui_effect_name(3), "Rainbow"), 0);
}

static void test_dog_customizer(void)
{
    uint32_t now;
    setup(&now);
    /* Tap Biscuit inside the Home WPM card to open the mascot customizer. */
    tap(&now, 170, 100);
    KB_CHECK(ui.dog_open);
    run(&now, 400);

    tap(&now, 30 + 36 * 2, 157);
    KB_CHECK_EQ(ui.set.dog_coat, 2);
    tap(&now, 210, 193);
    KB_CHECK_EQ(ui.set.dog_pattern, 2);
    tap(&now, 210, 227);
    KB_CHECK_EQ(ui.set.dog_neck, 2);
    tap(&now, 210, 261);
    KB_CHECK_EQ(ui.set.dog_head, 1);
    tap(&now, 30 + 36 * 4, 297);
    KB_CHECK_EQ(ui.set.dog_accent, 4);
    KB_CHECK(kb_ui_take_changes(&ui) & KB_UI_CHANGED_DOG);
    KB_CHECK_EQ(strcmp(kb_ui_dog_coat_name(ui.set.dog_coat), "Chocolate"), 0);
    KB_CHECK_EQ(strcmp(kb_ui_dog_pattern_name(ui.set.dog_pattern), "Dapple"), 0);
    KB_CHECK_EQ(strcmp(kb_ui_dog_neck_name(ui.set.dog_neck), "Bandana"), 0);
    KB_CHECK_EQ(strcmp(kb_ui_dog_head_name(ui.set.dog_head), "Glasses"), 0);

    tap(&now, 206, 25); /* Shuffle button */
    KB_CHECK(kb_ui_take_changes(&ui) & KB_UI_CHANGED_DOG);

    /* Knob + UI_OK/UI_BACK parity inside the customizer. */
    ui.dog_row = 2;
    kb_ui_key(&ui, KB_UI_KEY_OK, now);
    KB_CHECK(ui.editing);
    uint8_t before_neck = ui.set.dog_neck;
    kb_ui_knob(&ui, 1, now);
    KB_CHECK(ui.set.dog_neck != before_neck);
    kb_ui_key(&ui, KB_UI_KEY_BACK, now);
    KB_CHECK(!ui.editing);

    tap(&now, 44, 25); /* Back pill */
    KB_CHECK(!ui.dog_open);
}

int main(void)
{
    KB_RUN(test_gfx_basics);
    KB_RUN(test_text_measure_and_wrap);
    KB_RUN(test_approve_by_touch);
    KB_RUN(test_routine_deny_and_defer_by_touch);
    KB_RUN(test_details_and_later);
    KB_RUN(test_approve_by_knob_and_keys);
    KB_RUN(test_expiry_and_cancel_close_the_card);
    KB_RUN(test_risky_needs_a_hold_or_two_presses);
    KB_RUN(test_settings_stepper);
    KB_RUN(test_notifications);
    KB_RUN(test_tabs_settings_and_lights);
    KB_RUN(test_splash_and_idle);
    KB_RUN(test_dog_customizer);
    return KB_TEST_RESULT();
}
