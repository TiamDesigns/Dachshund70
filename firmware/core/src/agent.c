#include "kb/agent.h"

#include <errno.h>
#include <string.h>

#define NO_ID 0xFFFFu

/* Wrap-safe "a is at or after b" for millisecond clocks. */
static bool reached(uint32_t now, uint32_t when)
{
    return (int32_t)(now - when) >= 0;
}

void kb_agent_init(struct kb_agent *a)
{
    memset(a, 0, sizeof(*a));
    a->enabled = true;
}

static struct kb_agent_card *find(struct kb_agent *a, uint16_t id)
{
    for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        if (a->cards[i].used && a->cards[i].id == id) {
            return &a->cards[i];
        }
    }
    return NULL;
}

static bool options_valid(uint8_t kind, uint8_t count)
{
    switch (kind) {
    case KB_AGENT_NOTIFY: return count == 0;
    case KB_AGENT_APPROVE: return count >= 1 && count <= KB_AGENT_MAX_OPTIONS;
    case KB_AGENT_CHOICE: return count >= 2 && count <= KB_AGENT_MAX_OPTIONS;
    default: return false;
    }
}

int kb_agent_begin(struct kb_agent *a, uint16_t id, uint8_t source, uint8_t kind, uint8_t flags,
                   uint16_t timeout_s, uint8_t option_count, uint8_t selected)
{
    if (id == NO_ID || source >= KB_AGENT_SRC_COUNT || !options_valid(kind, option_count) ||
        (option_count > 0 && selected >= option_count) || (option_count == 0 && selected != 0) ||
        timeout_s > KB_AGENT_TIMEOUT_MAX_S ||
        (flags & (uint8_t)~(KB_AGENT_FLAG_DANGER | KB_AGENT_FLAG_MONO)) != 0) {
        return -EINVAL;
    }

    struct kb_agent_card *c = &a->staging;
    memset(c, 0, sizeof(*c));
    c->id = id;
    c->source = source;
    c->kind = kind;
    c->flags = flags;
    c->option_count = option_count;
    c->selected = selected;
    c->timeout_s = timeout_s ? timeout_s : KB_AGENT_TIMEOUT_DEFAULT_S;
    a->staging_open = true;
    return 0;
}

int kb_agent_text(struct kb_agent *a, uint16_t id, uint8_t field, uint16_t offset,
                  const uint8_t *data, size_t len)
{
    struct kb_agent_card *c = &a->staging;
    char *dst;
    size_t size;

    if (!a->staging_open || c->id != id) {
        return -ENOENT;
    }
    switch (field) {
    case KB_AGENT_FIELD_TITLE:
        dst = c->title;
        size = sizeof(c->title);
        break;
    case KB_AGENT_FIELD_DETAIL:
        dst = c->detail;
        size = sizeof(c->detail);
        break;
    case KB_AGENT_FIELD_BODY:
        dst = c->body;
        size = sizeof(c->body);
        break;
    case KB_AGENT_FIELD_INFO:
        dst = c->info;
        size = sizeof(c->info);
        break;
    default:
        if (field < KB_AGENT_FIELD_OPTION0 ||
            field - KB_AGENT_FIELD_OPTION0 >= c->option_count) {
            return -EINVAL;
        }
        dst = c->options[field - KB_AGENT_FIELD_OPTION0];
        size = KB_AGENT_OPTION_MAX;
        break;
    }
    /* Leave the last byte for the NUL, whatever the host sends. */
    if ((size_t)offset + len > size - 1) {
        return -ERANGE;
    }
    for (size_t i = 0; i < len; i++) {
        uint8_t ch = data[i];
        /* NUL ends the text; control characters other than newline become spaces. */
        dst[offset + i] = (char)(ch == 0 || ch == '\n' || ch >= 0x20 ? ch : ' ');
    }
    return 0;
}

static struct kb_agent_card *free_slot(struct kb_agent *a)
{
    struct kb_agent_card *oldest_notify = NULL;
    struct kb_agent_card *oldest_final = NULL;

    for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        struct kb_agent_card *c = &a->cards[i];
        if (!c->used) {
            return c;
        }
        if (c->state != KB_AGENT_STATE_WAITING) {
            if (!oldest_final || (int32_t)(c->done_ms - oldest_final->done_ms) < 0) {
                oldest_final = c;
            }
        } else if (c->kind == KB_AGENT_NOTIFY) {
            if (!oldest_notify || (int32_t)(c->shown_ms - oldest_notify->shown_ms) < 0) {
                oldest_notify = c;
            }
        }
    }
    /* Notifications go first; an unpolled answer is the host's loss after that. */
    return oldest_notify ? oldest_notify : oldest_final;
}

int kb_agent_show(struct kb_agent *a, uint16_t id, uint32_t now_ms)
{
    struct kb_agent_card *s = &a->staging;

    if (!a->staging_open || s->id != id) {
        return -ENOENT;
    }
    if (!a->enabled) {
        return -EPERM;
    }
    if (s->title[0] == '\0') {
        return -EINVAL;
    }
    for (uint8_t i = 0; i < s->option_count; i++) {
        if (s->options[i][0] == '\0') {
            return -EINVAL;
        }
    }

    struct kb_agent_card *slot = find(a, id);
    if (!slot) {
        slot = free_slot(a);
    }
    if (!slot) {
        return -EBUSY;
    }
    *slot = *s;
    slot->used = true;
    slot->state = KB_AGENT_STATE_WAITING;
    slot->shown_ms = now_ms;
    slot->deadline_ms = now_ms + (uint32_t)slot->timeout_s * 1000u;
    a->staging_open = false;
    a->generation++;
    return 0;
}

uint8_t kb_agent_poll(struct kb_agent *a, uint16_t id, uint8_t *choice)
{
    struct kb_agent_card *c = find(a, id);

    *choice = 0;
    if (!c) {
        return KB_AGENT_STATE_NONE;
    }
    uint8_t state = c->state;
    if (state == KB_AGENT_STATE_ANSWERED) {
        *choice = c->choice;
    }
    if (state != KB_AGENT_STATE_WAITING) {
        c->used = false;
    }
    return state;
}

int kb_agent_cancel(struct kb_agent *a, uint16_t id)
{
    struct kb_agent_card *c = find(a, id);
    if (a->staging_open && a->staging.id == id) {
        a->staging_open = false;
        if (!c) {
            return 0;
        }
    }
    if (!c) {
        return -ENOENT;
    }
    c->used = false;
    a->generation++;
    return 0;
}

void kb_agent_tick(struct kb_agent *a, uint32_t now_ms)
{
    for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        struct kb_agent_card *c = &a->cards[i];
        if (!c->used) {
            continue;
        }
        if (c->state == KB_AGENT_STATE_WAITING && reached(now_ms, c->deadline_ms)) {
            a->generation++;
            if (c->kind == KB_AGENT_NOTIFY) {
                c->used = false; /* nobody polls a notification */
                continue;
            }
            c->state = KB_AGENT_STATE_EXPIRED;
            c->done_ms = now_ms;
        } else if (c->state != KB_AGENT_STATE_WAITING &&
                   reached(now_ms, c->done_ms + KB_AGENT_KEEP_MS)) {
            c->used = false;
        }
    }
}

void kb_agent_set_enabled(struct kb_agent *a, bool enabled)
{
    if (!enabled) {
        memset(a->cards, 0, sizeof(a->cards));
        a->staging_open = false;
    }
    a->enabled = enabled;
    a->generation++;
}

const struct kb_agent_card *kb_agent_front(const struct kb_agent *a)
{
    const struct kb_agent_card *best = NULL;
    for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        const struct kb_agent_card *c = &a->cards[i];
        if (c->used && c->state == KB_AGENT_STATE_WAITING && c->kind != KB_AGENT_NOTIFY &&
            !c->snoozed && (!best || (int32_t)(c->shown_ms - best->shown_ms) < 0)) {
            best = c;
        }
    }
    return best;
}

const struct kb_agent_card *kb_agent_newest_notify(const struct kb_agent *a)
{
    const struct kb_agent_card *best = NULL;
    for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        const struct kb_agent_card *c = &a->cards[i];
        if (c->used && c->state == KB_AGENT_STATE_WAITING && c->kind == KB_AGENT_NOTIFY &&
            (!best || (int32_t)(c->shown_ms - best->shown_ms) >= 0)) {
            best = c;
        }
    }
    return best;
}

uint8_t kb_agent_pending(const struct kb_agent *a)
{
    uint8_t n = 0;
    for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        const struct kb_agent_card *c = &a->cards[i];
        if (c->used && c->state == KB_AGENT_STATE_WAITING && c->kind != KB_AGENT_NOTIFY) {
            n++;
        }
    }
    return n;
}

static struct kb_agent_card *waiting(struct kb_agent *a, uint16_t id)
{
    struct kb_agent_card *c = find(a, id);
    return c && c->state == KB_AGENT_STATE_WAITING ? c : NULL;
}

int kb_agent_answer(struct kb_agent *a, uint16_t id, uint8_t choice, uint32_t now_ms)
{
    struct kb_agent_card *c = waiting(a, id);
    if (!c || c->kind == KB_AGENT_NOTIFY) {
        return -ENOENT;
    }
    if (choice >= c->option_count) {
        return -EINVAL;
    }
    c->state = KB_AGENT_STATE_ANSWERED;
    c->choice = choice;
    c->done_ms = now_ms;
    a->generation++;
    return 0;
}

int kb_agent_dismiss(struct kb_agent *a, uint16_t id, uint32_t now_ms)
{
    struct kb_agent_card *c = waiting(a, id);
    if (!c) {
        return -ENOENT;
    }
    if (c->kind == KB_AGENT_NOTIFY) {
        c->used = false;
    } else {
        c->state = KB_AGENT_STATE_DISMISSED;
        c->done_ms = now_ms;
    }
    a->generation++;
    return 0;
}

const char *kb_agent_source_name(uint8_t source)
{
    switch (source) {
    case KB_AGENT_SRC_CLAUDE: return "Claude Code";
    case KB_AGENT_SRC_CODEX: return "Codex";
    case KB_AGENT_SRC_ANTIGRAVITY: return "Antigravity";
    default: return "Agent";
    }
}

int kb_agent_snooze(struct kb_agent *a, uint16_t id, bool snoozed)
{
    struct kb_agent_card *c = waiting(a, id);
    if (!c || c->kind == KB_AGENT_NOTIFY) {
        return -ENOENT;
    }
    if (c->snoozed != snoozed) {
        c->snoozed = snoozed;
        a->generation++;
    }
    return 0;
}

const struct kb_agent_card *kb_agent_find(const struct kb_agent *a, uint16_t id)
{
    for (size_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        if (a->cards[i].used && a->cards[i].id == id) {
            return &a->cards[i];
        }
    }
    return NULL;
}
