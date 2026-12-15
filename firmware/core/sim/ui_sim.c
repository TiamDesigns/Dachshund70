/*
 * Screen simulator: runs the keyboard's screen UI (kb/ui.h) on the host from
 * a script of timed events and writes the frames as raw RGB24 to stdout, so
 * ffmpeg can turn them into a video or PNGs. Same code as the firmware, so
 * the frames are what the panel shows.
 *
 *   ui_sim script.txt [fps] > frames.rgb
 *   ui_sim script.txt 30 | ffmpeg -f rawvideo -pix_fmt rgb24 -s 240x320 -r 30 -i - out.mp4
 *   ui_sim --still t_ms script.txt > frame.rgb     (one frame at t_ms)
 *   UI_SIM_NO_FINGERS=1 ...                        (no fingertips drawn)
 *   UI_SIM_FROM=t_ms ui_sim script.txt 24 > ...    (skip the frames before t_ms,
 *                                                   e.g. to warm up a scene)
 *
 * Script: one event per line, "<t_ms> <command> [args]"; '#' starts a comment.
 *   splash <ms>
 *   status key=value ...    board owner layer layer_index wpm caps(0/1) num(0/1)
 *   set key=value ...       theme(cream/den) effect brightness speed hue
 *   page <home|lights|settings|inbox>
 *   tap <x> <y> [hold_ms]   (default 110 ms)
 *   drag <x0> <y0> <x1> <y1> <ms>
 *   swipe <x0> <y0> <x1> <y1> <ms> [hold_ms]   (eased; the finger rests at
 *                           the end for hold_ms before it lifts)
 *   knob <steps>
 *   key <ok|back|next|prev>
 *   card id=N src=claude|codex|antigravity|other kind=approve|choice|notify
 *        timeout=S flags=mono,danger sel=N title="..." detail="..." body="..."
 *        opts="A|B|C" info="Why: ...\nFolder: ..."  (details behind a tap)
 *   cancel <id>
 *   poll <id>               (frees an answered card, as the host would)
 *   caption "..." / terminal "..."   (ignored here; for the video compositor)
 *   end
 * Touch points are drawn as a translucent fingertip (not part of the UI).
 * Events are echoed to stderr as they fire, as JSON lines with the frame.
 */
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "kb/agent.h"
#include "kb/gfx.h"
#include "kb/screen.h"
#include "kb/ui.h"

#define MAX_EVENTS 512
#define MAX_LINE   1024

struct event {
    uint32_t t;
    char line[MAX_LINE];
};

static struct event events[MAX_EVENTS];
static int event_count;

/* Touch playback */
struct touch {
    bool active;
    uint32_t t0, t1, t2; /* down, at the end, lifted */
    bool ease;
    int x0, y0, x1, y1;
};
static struct touch touches[8];
static uint32_t ripple_t;
static int ripple_x, ripple_y;
static bool ripple_on;

static const char *arg_value(const char *line, const char *key, char *out, size_t size)
{
    char pat[32];
    snprintf(pat, sizeof(pat), " %s=", key);
    const char *p = strstr(line, pat);
    if (!p) {
        return NULL;
    }
    p += strlen(pat);
    size_t n = 0;
    if (*p == '"') {
        p++;
        while (*p && *p != '"' && n + 1 < size) {
            if (*p == '\\' && p[1] == 'n') {
                out[n++] = '\n';
                p += 2;
                continue;
            }
            out[n++] = *p++;
        }
    } else {
        while (*p && !isspace((unsigned char)*p) && n + 1 < size) {
            out[n++] = *p++;
        }
    }
    out[n] = '\0';
    return out;
}

static int arg_int(const char *line, const char *key, int dflt)
{
    char v[32];
    return arg_value(line, key, v, sizeof(v)) ? atoi(v) : dflt;
}

/* Map a few UTF-8 characters to the font's extra codes, as host-lib does. */
static void to_screen_text(char *s)
{
    char *w = s;
    for (const unsigned char *r = (const unsigned char *)s; *r;) {
        if (r[0] == 0xE2 && r[1] == 0x80 && r[2] == 0xA6) {
            *w++ = (char)127;
            r += 3;
        } else if (r[0] == 0xE2 && r[1] == 0x80 && r[2] == 0xA2) {
            *w++ = (char)128;
            r += 3;
        } else if (r[0] == 0xE2 && r[1] == 0x86 && r[2] == 0x92) {
            *w++ = (char)130;
            r += 3;
        } else if (r[0] == 0xC2 && r[1] == 0xB7) {
            *w++ = (char)128; /* middle dot -> bullet */
            r += 2;
        } else if (r[0] == 0xC2 && r[1] == 0xB0) {
            *w++ = (char)129;
            r += 2;
        } else if (r[0] < 0x80) {
            *w++ = (char)*r++;
        } else {
            r++;
        }
    }
    *w = '\0';
}

static void put_text(struct kb_agent *a, uint16_t id, uint8_t field, const char *text)
{
    char buf[KB_AGENT_BODY_MAX];
    snprintf(buf, sizeof(buf), "%s", text);
    to_screen_text(buf);
    size_t len = strlen(buf);
    for (size_t off = 0; off < len; off += 55) {
        size_t n = len - off < 55 ? len - off : 55;
        if (kb_agent_text(a, id, field, (uint16_t)off, (const uint8_t *)buf + off, n) != 0) {
            fprintf(stderr, "ui_sim: text too long for field %u\n", field);
            return;
        }
    }
}

static uint8_t source_of(const char *s)
{
    if (!strcmp(s, "claude")) return KB_AGENT_SRC_CLAUDE;
    if (!strcmp(s, "codex")) return KB_AGENT_SRC_CODEX;
    if (!strcmp(s, "antigravity")) return KB_AGENT_SRC_ANTIGRAVITY;
    return KB_AGENT_SRC_OTHER;
}

static void run_event(struct kb_ui *ui, struct kb_agent *a, const char *line, uint32_t now)
{
    char cmd[32] = {0};
    sscanf(line, "%31s", cmd);
    const char *rest = line + strlen(cmd);

    if (!strcmp(cmd, "splash")) {
        kb_ui_splash(ui, (uint16_t)atoi(rest), now);
    } else if (!strcmp(cmd, "status")) {
        char v[64];
        if (arg_value(line, "board", v, sizeof(ui->status.board))) memcpy(ui->status.board, v, sizeof(ui->status.board));
        if (arg_value(line, "owner", v, sizeof(ui->status.owner))) memcpy(ui->status.owner, v, sizeof(ui->status.owner));
        if (arg_value(line, "layer", v, sizeof(ui->status.layer))) memcpy(ui->status.layer, v, sizeof(ui->status.layer));
        ui->status.layer_index = (uint8_t)arg_int(line, "layer_index", ui->status.layer_index);
        ui->status.wpm = (uint16_t)arg_int(line, "wpm", ui->status.wpm);
        int caps = arg_int(line, "caps", -1), num = arg_int(line, "num", -1);
        if (caps >= 0) ui->status.locks = (uint8_t)(caps ? ui->status.locks | KB_LOCK_CAPS : ui->status.locks & ~KB_LOCK_CAPS);
        if (num >= 0) ui->status.locks = (uint8_t)(num ? ui->status.locks | KB_LOCK_NUM : ui->status.locks & ~KB_LOCK_NUM);
        kb_ui_invalidate(ui);
    } else if (!strcmp(cmd, "set")) {
        char v[32];
        if (arg_value(line, "theme", v, sizeof(v))) ui->set.theme = !strcmp(v, "den") ? KB_UI_THEME_DEN : KB_UI_THEME_CREAM;
        ui->set.effect = (uint8_t)arg_int(line, "effect", ui->set.effect);
        ui->set.brightness = (uint8_t)arg_int(line, "brightness", ui->set.brightness);
        ui->set.speed = (uint8_t)arg_int(line, "speed", ui->set.speed);
        ui->set.hue = (uint8_t)arg_int(line, "hue", ui->set.hue);
        kb_ui_invalidate(ui);
    } else if (!strcmp(cmd, "page")) {
        char v[16] = {0};
        sscanf(rest, "%15s", v);
        uint8_t pg = !strcmp(v, "lights") ? KB_UI_LIGHTS : !strcmp(v, "settings") ? KB_UI_SETTINGS
                   : !strcmp(v, "inbox") ? KB_UI_INBOX : KB_UI_HOME;
        kb_ui_show_page(ui, pg, now);
    } else if (!strcmp(cmd, "tap") || !strcmp(cmd, "drag") || !strcmp(cmd, "swipe")) {
        int x0 = 0, y0 = 0, x1 = 0, y1 = 0, ms = 110, hold = 0;
        if (!strcmp(cmd, "tap")) {
            int n = sscanf(rest, "%d %d %d", &x0, &y0, &ms);
            if (n < 3) ms = 110;
            x1 = x0;
            y1 = y0;
        } else {
            sscanf(rest, "%d %d %d %d %d %d", &x0, &y0, &x1, &y1, &ms, &hold);
        }
        bool ease = !strcmp(cmd, "swipe");
        for (size_t i = 0; i < 8; i++) {
            if (!touches[i].active) {
                touches[i] = (struct touch){true,  now, now + (uint32_t)ms,
                                            now + (uint32_t)(ms + hold), ease, x0, y0, x1, y1};
                break;
            }
        }
    } else if (!strcmp(cmd, "knob")) {
        kb_ui_knob(ui, (int8_t)atoi(rest), now);
    } else if (!strcmp(cmd, "key")) {
        char v[16] = {0};
        sscanf(rest, "%15s", v);
        uint8_t k = !strcmp(v, "back") ? KB_UI_KEY_BACK : !strcmp(v, "next") ? KB_UI_KEY_NEXT
                  : !strcmp(v, "prev") ? KB_UI_KEY_PREV : KB_UI_KEY_OK;
        kb_ui_key(ui, k, now);
    } else if (!strcmp(cmd, "card")) {
        char v[KB_AGENT_BODY_MAX];
        uint16_t id = (uint16_t)arg_int(line, "id", 1);
        uint8_t src = source_of(arg_value(line, "src", v, sizeof(v)) ? v : "other");
        uint8_t kind = KB_AGENT_NOTIFY;
        if (arg_value(line, "kind", v, sizeof(v))) {
            kind = !strcmp(v, "approve") ? KB_AGENT_APPROVE : !strcmp(v, "choice") ? KB_AGENT_CHOICE : KB_AGENT_NOTIFY;
        }
        uint8_t flags = 0;
        if (arg_value(line, "flags", v, sizeof(v))) {
            if (strstr(v, "mono")) flags |= KB_AGENT_FLAG_MONO;
            if (strstr(v, "danger")) flags |= KB_AGENT_FLAG_DANGER;
        }
        char opts[128] = {0};
        char *opt[KB_AGENT_MAX_OPTIONS] = {0};
        uint8_t n = 0;
        if (arg_value(line, "opts", opts, sizeof(opts))) {
            for (char *tok = strtok(opts, "|"); tok && n < KB_AGENT_MAX_OPTIONS; tok = strtok(NULL, "|")) {
                opt[n++] = tok;
            }
        }
        int err = kb_agent_begin(a, id, src, kind, flags, (uint16_t)arg_int(line, "timeout", 60), n,
                                 (uint8_t)arg_int(line, "sel", 0));
        if (err) {
            fprintf(stderr, "ui_sim: bad card (%d): %s\n", err, line);
            return;
        }
        if (arg_value(line, "title", v, sizeof(v))) put_text(a, id, KB_AGENT_FIELD_TITLE, v);
        if (arg_value(line, "detail", v, sizeof(v))) put_text(a, id, KB_AGENT_FIELD_DETAIL, v);
        if (arg_value(line, "body", v, sizeof(v))) put_text(a, id, KB_AGENT_FIELD_BODY, v);
        if (arg_value(line, "info", v, sizeof(v))) put_text(a, id, KB_AGENT_FIELD_INFO, v);
        for (uint8_t i = 0; i < n; i++) {
            put_text(a, id, (uint8_t)(KB_AGENT_FIELD_OPTION0 + i), opt[i]);
        }
        if (kb_agent_show(a, id, now) != 0) {
            fprintf(stderr, "ui_sim: card not shown: %s\n", line);
        }
    } else if (!strcmp(cmd, "cancel")) {
        kb_agent_cancel(a, (uint16_t)atoi(rest));
    } else if (!strcmp(cmd, "poll")) {
        uint8_t choice;
        uint8_t st = kb_agent_poll(a, (uint16_t)atoi(rest), &choice);
        fprintf(stderr, "{\"poll\":%d,\"state\":%u,\"choice\":%u}\n", atoi(rest), st, choice);
    }
}

/* Where a touch's finger is at now. Swipes ease in and out. */
static void touch_pos(const struct touch *t, uint32_t now, int *x, int *y)
{
    int span = (int)(t->t1 - t->t0);
    int el = now >= t->t1 ? span : (int)(now - t->t0);
    int f = span ? el * 1024 / span : 1024;
    if (t->ease) {
        f = f < 512 ? 2 * f * f / 1024 : 1024 - 2 * (1024 - f) * (1024 - f) / 1024;
    }
    *x = t->x0 + (t->x1 - t->x0) * f / 1024;
    *y = t->y0 + (t->y1 - t->y0) * f / 1024;
}

static void touch_step(struct kb_ui *ui, uint32_t now)
{
    for (size_t i = 0; i < 8; i++) {
        struct touch *t = &touches[i];
        if (!t->active || now < t->t0) {
            continue;
        }
        if (now >= t->t2) {
            kb_ui_touch(ui, true, (int16_t)t->x1, (int16_t)t->y1, now);
            kb_ui_touch(ui, false, (int16_t)t->x1, (int16_t)t->y1, now);
            ripple_on = true;
            ripple_t = now;
            ripple_x = t->x1;
            ripple_y = t->y1;
            t->active = false;
            continue;
        }
        int x, y;
        touch_pos(t, now, &x, &y);
        kb_ui_touch(ui, true, (int16_t)x, (int16_t)y, now);
    }
}

static void draw_fingers(struct kb_gfx *g, uint32_t now)
{
    for (size_t i = 0; i < 8; i++) {
        struct touch *t = &touches[i];
        if (!t->active || now < t->t0) {
            continue;
        }
        int x, y;
        touch_pos(t, now, &x, &y);
        kb_gfx_circle(g, (int16_t)x, (int16_t)y, 17, 0x2A1F19, 70);
        kb_gfx_round_outline(g, (int16_t)(x - 17), (int16_t)(y - 17), 34, 34, 17, 2, 0xFFFFFF, 200);
    }
    if (ripple_on) {
        uint32_t el = now - ripple_t;
        if (el > 400) {
            ripple_on = false;
            return;
        }
        int r = 17 + (int)el * 18 / 400;
        int a = 200 - (int)el * 200 / 400;
        kb_gfx_round_outline(g, (int16_t)(ripple_x - r), (int16_t)(ripple_y - r), (int16_t)(2 * r),
                             (int16_t)(2 * r), (int16_t)r, 2, 0xFFFFFF, (uint8_t)a);
    }
}

static int load(const char *path)
{
    FILE *f = fopen(path, "r");
    if (!f) {
        perror(path);
        return -1;
    }
    char line[MAX_LINE];
    while (fgets(line, sizeof(line), f) && event_count < MAX_EVENTS) {
        char *p = line;
        while (isspace((unsigned char)*p)) p++;
        if (*p == '#' || *p == '\0') continue;
        char *nl = strchr(p, '\n');
        if (nl) *nl = '\0';
        char *end;
        long t = strtol(p, &end, 10);
        if (end == p) continue;
        while (isspace((unsigned char)*end)) end++;
        events[event_count].t = (uint32_t)t;
        snprintf(events[event_count].line, MAX_LINE, "%s", end);
        event_count++;
    }
    fclose(f);
    return 0;
}

int main(int argc, char **argv)
{
    long still = -1;
    int ai = 1;
    if (argc > 2 && !strcmp(argv[1], "--still")) {
        still = atol(argv[2]);
        ai = 3;
    }
    if (argc <= ai) {
        fprintf(stderr, "usage: ui_sim [--still t_ms] script.txt [fps]\n");
        return 2;
    }
    if (load(argv[ai]) != 0) {
        return 1;
    }
    int fps = argc > ai + 1 ? atoi(argv[ai + 1]) : 30;
    if (fps <= 0) fps = 30;

    long from = getenv("UI_SIM_FROM") ? atol(getenv("UI_SIM_FROM")) : 0;
    uint32_t end = 0;
    for (int i = 0; i < event_count; i++) {
        if (!strncmp(events[i].line, "end", 3)) end = events[i].t;
        if (events[i].t > end) end = events[i].t;
    }

    static struct kb_agent agent;
    static struct kb_ui ui;
    static uint16_t frame[KB_UI_W * KB_UI_H];
    static uint8_t rgb[KB_UI_W * KB_UI_H * 3];
    kb_agent_init(&agent);
    kb_ui_init(&ui, &agent, 0);

    int next = 0;
    uint32_t step = 1000u / (uint32_t)fps;
    uint32_t sim_step = 5; /* input and timers advance in 5 ms steps between frames */
    uint32_t now = 0;
    long frame_no = 0;
    for (uint32_t ft = 0; ft <= end; ft = (uint32_t)((frame_no + 1) * 1000 / fps), frame_no++) {
        for (; now <= ft; now += sim_step) {
            while (next < event_count && events[next].t <= now) {
                fprintf(stderr, "{\"frame\":%ld,\"t\":%u,\"event\":\"%s\"}\n", frame_no, events[next].t, events[next].line);
                run_event(&ui, &agent, events[next].line, now);
                next++;
            }
            touch_step(&ui, now);
            kb_agent_tick(&agent, now);
            (void)kb_ui_tick(&ui, now);
        }
        if ((still >= 0 && (long)ft < still) || (long)ft < from) {
            continue;
        }
        struct kb_gfx g;
        kb_gfx_band(&g, frame, KB_UI_W, 0, KB_UI_H);
        kb_ui_draw(&ui, &g);
        if (!getenv("UI_SIM_NO_FINGERS")) {
            draw_fingers(&g, ft);
        }
        for (size_t i = 0; i < (size_t)KB_UI_W * KB_UI_H; i++) {
            uint16_t v = frame[i];
            unsigned r5 = (v >> 11) & 31u, g6 = (v >> 5) & 63u, b5 = v & 31u;
            rgb[i * 3] = (uint8_t)((r5 << 3) | (r5 >> 2));
            rgb[i * 3 + 1] = (uint8_t)((g6 << 2) | (g6 >> 4));
            rgb[i * 3 + 2] = (uint8_t)((b5 << 3) | (b5 >> 2));
        }
        fwrite(rgb, 1, sizeof(rgb), stdout);
        if (still >= 0) {
            break;
        }
        (void)step;
    }
    return 0;
}
