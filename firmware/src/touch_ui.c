/*
 * The colour touch screen UI (kb/ui.h) on a Zephyr display, with the touch
 * controller polled over I2C, the knob and the UI_* keys, and the AI agent
 * cards the config protocol uploads. See touch_ui.h.
 *
 * One thread owns the UI. Everything that touches the UI's state or the
 * agent cards runs with keyboard_lock() held (the lock the config protocol
 * takes); drawing and the SPI writes run without it. Other threads only
 * leave inputs in a queue and status in a small struct, then wake the
 * thread.
 */

#include "touch_ui.h"

#include <string.h>

#include <zephyr/device.h>
#include <zephyr/drivers/display.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/byteorder.h>
#include <zephyr/sys/util.h>

#include "kb/settings.h"
#include "kb/ui.h"
#include "keyboard.h"
#include "status_screen.h"

LOG_MODULE_REGISTER(touch_ui, LOG_LEVEL_INF);

#define UI_NODE DT_COMPAT_GET_ANY_STATUS_OKAY(dachshund_touch_ui)
#define HAS_UI_NODE DT_NODE_EXISTS(UI_NODE)
#define HAS_BACKLIGHT (HAS_UI_NODE && DT_NODE_HAS_PROP(UI_NODE, backlight_gpios))
#define HAS_TOUCH (HAS_UI_NODE && DT_NODE_HAS_PROP(UI_NODE, touch))

#define BAND_ROWS CONFIG_KB_TOUCH_UI_BAND_ROWS
#define FRAME_MS 33         /* while something moves */
#define IDLE_WAKE_MS 1000   /* the card countdown and "2m ago" */
#define SAVE_DELAY_MS 3000  /* settings changed on the screen are saved after this */
#define SPLASH_MS 1800

static const struct device *const display = DEVICE_DT_GET(DT_CHOSEN(zephyr_display));

#if HAS_BACKLIGHT
static const struct gpio_dt_spec backlight = GPIO_DT_SPEC_GET(UI_NODE, backlight_gpios);
#endif
#if HAS_TOUCH
static const struct i2c_dt_spec touch = I2C_DT_SPEC_GET(DT_PHANDLE(UI_NODE, touch));
#endif

static struct kb_agent agent;
static struct kb_ui ui;
static uint16_t band[KB_UI_W * BAND_ROWS];
static bool swap_bytes;
static bool ready;
static bool dark;
static atomic_t knob_wanted;

/* Inputs from other threads */
struct ui_input {
    uint8_t type; /* 0 knob, 1 key */
    int8_t value;
};
K_MSGQ_DEFINE(input_q, sizeof(struct ui_input), 16, 1);
static K_SEM_DEFINE(wake, 0, 1);

/* Status from other threads, copied into the UI by its thread. */
static struct k_spinlock status_lock;
static struct kb_ui_status status_in;
static bool status_dirty;

/* Key presses for the WPM tile: 12 slots of 5 s. */
static atomic_t presses_now;
static uint16_t press_slots[12];
static uint8_t press_slot;
static int64_t press_slot_at;

static void save_handler(struct k_work *work)
{
    ARG_UNUSED(work);
    int err = keyboard_save();
    if (err) {
        LOG_WRN("saving the screen's settings failed (%d)", err);
    }
}
static K_WORK_DELAYABLE_DEFINE(save_work, save_handler);

struct kb_agent *touch_ui_agent(void)
{
    return &agent;
}

void touch_ui_agent_changed(void)
{
    k_sem_give(&wake);
}

bool touch_ui_wants_knob(void)
{
    return atomic_get(&knob_wanted) != 0;
}

void touch_ui_knob(int8_t steps)
{
    struct ui_input in = {0, steps};
    (void)k_msgq_put(&input_q, &in, K_NO_WAIT);
    k_sem_give(&wake);
}

void touch_ui_key(uint8_t key)
{
    struct ui_input in = {1, (int8_t)key};
    (void)k_msgq_put(&input_q, &in, K_NO_WAIT);
    k_sem_give(&wake);
}

void touch_ui_count_presses(uint8_t n)
{
    atomic_add(&presses_now, n);
}

/* ---- status_screen.h ---- */

#define UPDATE_STATUS(assignments)                                                      \
    do {                                                                                \
        k_spinlock_key_t key_ = k_spin_lock(&status_lock);                               \
        assignments;                                                                    \
        status_dirty = true;                                                            \
        k_spin_unlock(&status_lock, key_);                                               \
        k_sem_give(&wake);                                                              \
    } while (0)

void status_screen_set_layer(uint8_t layer)
{
    UPDATE_STATUS({
        status_in.layer_index = layer;
        if (layer == 0) {
            strcpy(status_in.layer, "Base");
        } else if (layer == 1) {
            strcpy(status_in.layer, "Fn");
        } else {
            snprintf(status_in.layer, sizeof(status_in.layer), "Layer %u", layer);
        }
    });
}

void status_screen_set_locks(uint8_t locks)
{
    UPDATE_STATUS(status_in.locks = locks);
}

void status_screen_set_battery(int8_t pct, bool charging)
{
    UPDATE_STATUS({
        status_in.battery_pct = pct;
        status_in.charging = charging;
    });
}

void status_screen_set_transport(uint8_t transport, uint8_t ble_profile)
{
    ARG_UNUSED(ble_profile);
    UPDATE_STATUS(status_in.transport = transport);
}

int status_screen_set_layout(const struct kb_screen_layout *layout)
{
    ARG_UNUSED(layout);
    return -ENOTSUP; /* the text layouts are for the text screen */
}

static void set_backlight(bool on)
{
#if HAS_BACKLIGHT
    (void)gpio_pin_set_dt(&backlight, on ? 1 : 0);
#else
    ARG_UNUSED(on);
#endif
    if (on) {
        (void)display_blanking_off(display);
    } else {
        (void)display_blanking_on(display);
    }
}

void status_screen_set_dark(bool is_dark)
{
    if (!ready || is_dark == dark) {
        return;
    }
    dark = is_dark;
    set_backlight(!is_dark);
    k_sem_give(&wake);
}

void status_screen_off(void)
{
    if (!ready) {
        return;
    }
    ready = false;
    set_backlight(false);
}

/* ---- Touch (CST328, polled) ---- */

#if HAS_TOUCH
#define CST328_REG_POINTS 0xD000u
#define CST328_REG_COUNT  0xD005u

static int cst328_read(uint16_t reg, uint8_t *buf, size_t len)
{
    uint8_t addr[2];
    sys_put_be16(reg, addr);
    return i2c_write_read_dt(&touch, addr, sizeof(addr), buf, len);
}

static int cst328_write8(uint16_t reg, uint8_t v)
{
    uint8_t msg[3] = {(uint8_t)(reg >> 8), (uint8_t)reg, v};
    return i2c_write_dt(&touch, msg, sizeof(msg));
}

/* The first touch point in screen pixels; false if no finger is down. */
static bool touch_read(int16_t *x, int16_t *y)
{
    uint8_t count;
    uint8_t p[7];

    if (cst328_read(CST328_REG_COUNT, &count, 1) != 0) {
        return false;
    }
    count &= 0x0Fu;
    if (count == 0 || count > 5) {
        (void)cst328_write8(CST328_REG_COUNT, 0);
        return false;
    }
    if (cst328_read(CST328_REG_POINTS, p, sizeof(p)) != 0) {
        return false;
    }
    (void)cst328_write8(CST328_REG_COUNT, 0);
    if ((p[0] & 0x0Fu) != 0x06u) { /* 6: pressed */
        return false;
    }
    int tx = (p[1] << 4) | (p[3] >> 4);
    int ty = (p[2] << 4) | (p[3] & 0x0Fu);
    if (DT_PROP(UI_NODE, touchscreen_swapped_x_y)) {
        int t = tx;
        tx = ty;
        ty = t;
    }
    tx = tx * KB_UI_W / DT_PROP(UI_NODE, touchscreen_size_x);
    ty = ty * KB_UI_H / DT_PROP(UI_NODE, touchscreen_size_y);
    if (DT_PROP(UI_NODE, touchscreen_inverted_x)) {
        tx = KB_UI_W - 1 - tx;
    }
    if (DT_PROP(UI_NODE, touchscreen_inverted_y)) {
        ty = KB_UI_H - 1 - ty;
    }
    *x = (int16_t)CLAMP(tx, 0, KB_UI_W - 1);
    *y = (int16_t)CLAMP(ty, 0, KB_UI_H - 1);
    return true;
}
#endif

/* ---- Settings both ways ---- */

/* The board's live settings into the UI (the app may have changed them). */
static void settings_to_ui(const struct kb_settings *s)
{
    ui.set.debounce_ms = (uint8_t)CLAMP(s->debounce_ms, 1, 30);
    ui.set.tapping_term_ms = (uint16_t)CLAMP(s->tapping_term_ms, 100, 500);
    ui.set.nkro = s->nkro;
    ui.set.sleep_min = s->sleep_timeout_min;
    ui.set.brightness = s->indicator_brightness;
    memcpy(ui.status.owner, s->name, MIN(sizeof(ui.status.owner) - 1, sizeof(s->name)));
    ui.status.owner[sizeof(ui.status.owner) - 1] = '\0';
}

static void ui_to_settings(struct kb_settings *s)
{
    struct kb_settings next = *s;
    next.debounce_ms = ui.set.debounce_ms;
    next.tapping_term_ms = ui.set.tapping_term_ms;
    next.nkro = ui.set.nkro;
    next.sleep_timeout_min = ui.set.sleep_min;
    next.indicator_brightness = ui.set.brightness;
    if (!kb_settings_valid(&next)) {
        LOG_WRN("screen settings out of range; not applied");
        return;
    }
    *s = next;
    keyboard_settings_changed();
    k_work_reschedule(&save_work, K_MSEC(SAVE_DELAY_MS));
}

/* ---- The thread ---- */

static void update_wpm(int64_t now)
{
    if (now - press_slot_at >= 5000) {
        press_slot = (uint8_t)((press_slot + 1u) % ARRAY_SIZE(press_slots));
        press_slots[press_slot] = 0;
        press_slot_at = now;
    }
    press_slots[press_slot] = (uint16_t)(press_slots[press_slot] + atomic_clear(&presses_now));
    uint32_t total = 0;
    for (size_t i = 0; i < ARRAY_SIZE(press_slots); i++) {
        total += press_slots[i];
    }
    uint16_t wpm = (uint16_t)(total / 5u); /* presses in the last minute, 5 a word */
    if (wpm != ui.status.wpm) {
        ui.status.wpm = wpm;
        kb_ui_invalidate(&ui);
    }
}

static void draw_frame(void)
{
    struct display_buffer_descriptor desc = {
        .buf_size = sizeof(band),
        .width = KB_UI_W,
        .height = BAND_ROWS,
        .pitch = KB_UI_W,
    };
    for (int16_t y = 0; y < KB_UI_H; y = (int16_t)(y + BAND_ROWS)) {
        int16_t rows = (int16_t)MIN(BAND_ROWS, KB_UI_H - y);
        struct kb_gfx g;
        kb_gfx_band(&g, band, KB_UI_W, y, rows);
        kb_ui_draw(&ui, &g);
        if (swap_bytes) {
            for (size_t i = 0; i < (size_t)KB_UI_W * rows; i++) {
                band[i] = __builtin_bswap16(band[i]);
            }
        }
        desc.height = (uint16_t)rows;
        desc.buf_size = (uint32_t)(KB_UI_W * rows * 2);
        int err = display_write(display, 0, (uint16_t)y, &desc, band);
        if (err) {
            LOG_ERR("display write failed (%d)", err);
            return;
        }
    }
}

static void ui_thread(void *a, void *b, void *c)
{
    ARG_UNUSED(a);
    ARG_UNUSED(b);
    ARG_UNUSED(c);
    bool touching = false;
    int16_t tx = 0, ty = 0;

    for (;;) {
        bool redraw = false;
        uint32_t now = k_uptime_get_32();

#if HAS_TOUCH
        int16_t x, y;
        bool down = ready && !dark && touch_read(&x, &y);
#endif

        keyboard_lock();
        struct kb_settings *s = keyboard_settings();

        /* Status from the other threads */
        k_spinlock_key_t key = k_spin_lock(&status_lock);
        if (status_dirty) {
            char owner[sizeof(ui.status.owner)];
            memcpy(owner, ui.status.owner, sizeof(owner));
            uint16_t wpm = ui.status.wpm;
            memcpy(ui.status.layer, status_in.layer, sizeof(ui.status.layer));
            ui.status.layer_index = status_in.layer_index;
            ui.status.locks = status_in.locks;
            ui.status.transport = status_in.transport;
            ui.status.battery_pct = status_in.battery_pct;
            ui.status.charging = status_in.charging;
            memcpy(ui.status.owner, owner, sizeof(owner));
            ui.status.wpm = wpm;
            status_dirty = false;
            kb_ui_invalidate(&ui);
        }
        k_spin_unlock(&status_lock, key);

        struct ui_input in;
        while (k_msgq_get(&input_q, &in, K_NO_WAIT) == 0) {
            if (in.type == 0) {
                kb_ui_knob(&ui, in.value, now);
            } else {
                kb_ui_key(&ui, (uint8_t)in.value, now);
            }
        }
#if HAS_TOUCH
        if (down) {
            tx = x;
            ty = y;
            kb_ui_touch(&ui, true, x, y, now);
            touching = true;
        } else if (touching) {
            kb_ui_touch(&ui, false, tx, ty, now);
            touching = false;
        }
#else
        ARG_UNUSED(tx);
        ARG_UNUSED(ty);
#endif

        kb_agent_tick(&agent, now);
        update_wpm(k_uptime_get());
        uint32_t changes = kb_ui_take_changes(&ui);
        if (changes & (KB_UI_CHANGED_SETTINGS | KB_UI_CHANGED_LIGHTS)) {
            ui_to_settings(s);
        } else {
            settings_to_ui(s);
        }
        if (changes & KB_UI_CHANGED_SCREEN) {
            set_backlight(ui.set.screen_pct > 0 && !dark);
        }
        if (ready && !dark) {
            redraw = kb_ui_tick(&ui, now);
        }
        atomic_set(&knob_wanted, kb_ui_wants_knob(&ui, now) ? 1 : 0);
        bool moving = ui.card_open || ui.toast_open || touching;
        keyboard_unlock();

        if (redraw) {
            draw_frame();
        }

        k_timeout_t wait = K_MSEC(IDLE_WAKE_MS);
        if (redraw || moving) {
            wait = K_MSEC(FRAME_MS);
        } else if (HAS_TOUCH && ready && !dark) {
            wait = K_MSEC(CONFIG_KB_TOUCH_UI_POLL_MS);
        }
        (void)k_sem_take(&wake, wait);
    }
}

K_THREAD_STACK_DEFINE(ui_stack, CONFIG_KB_TOUCH_UI_STACK_SIZE);
static struct k_thread ui_thread_data;

int status_screen_init(void)
{
    struct display_capabilities caps;

    if (!device_is_ready(display)) {
        LOG_ERR("display not ready (is the panel connected?)");
        return -ENODEV;
    }
    display_get_capabilities(display, &caps);
    if (caps.x_resolution != KB_UI_W || caps.y_resolution != KB_UI_H) {
        LOG_ERR("the UI needs a %ux%u panel, this one is %ux%u", KB_UI_W, KB_UI_H,
                caps.x_resolution, caps.y_resolution);
        return -ENOTSUP;
    }
    if (caps.current_pixel_format == PIXEL_FORMAT_RGB_565X) {
        swap_bytes = true;
    } else if (caps.current_pixel_format != PIXEL_FORMAT_RGB_565 &&
               display_set_pixel_format(display, PIXEL_FORMAT_RGB_565) != 0) {
        LOG_ERR("the panel takes no RGB565");
        return -ENOTSUP;
    }

#if HAS_BACKLIGHT
    if (!gpio_is_ready_dt(&backlight) ||
        gpio_pin_configure_dt(&backlight, GPIO_OUTPUT_INACTIVE) != 0) {
        LOG_WRN("no backlight control");
    }
#endif
#if HAS_TOUCH
    if (!i2c_is_ready_dt(&touch)) {
        LOG_WRN("touch controller not ready: knob and keys only");
    }
#endif

    kb_agent_init(&agent);
    uint32_t now = k_uptime_get_32();
    keyboard_lock();
    kb_ui_init(&ui, &agent, now);
    settings_to_ui(keyboard_settings());
    keyboard_unlock();
    status_screen_set_layer(0);
    status_screen_set_transport(KB_TRANSPORT_NONE, 0);
    kb_ui_splash(&ui, SPLASH_MS, now);

    ready = true;
    draw_frame(); /* the first frame before the backlight comes on */
    set_backlight(true);

    k_thread_create(&ui_thread_data, ui_stack, K_THREAD_STACK_SIZEOF(ui_stack), ui_thread, NULL,
                    NULL, NULL, CONFIG_KB_TOUCH_UI_PRIORITY, 0, K_NO_WAIT);
    k_thread_name_set(&ui_thread_data, "kb_touch_ui");
    LOG_INF("touch UI %ux%u%s", KB_UI_W, KB_UI_H, HAS_TOUCH ? ", touch" : ", knob and keys");
    return 0;
}
