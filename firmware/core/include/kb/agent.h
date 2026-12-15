/*
 * AI agent cards: notifications, approvals and questions that coding tools
 * (Claude Code, Codex, Antigravity) send to the keyboard's screen through
 * the host bridge, and the answers the user gives on the keyboard.
 *
 * The host uploads a card in pieces over the config protocol (agent_begin,
 * agent_text, agent_show), then polls for the answer (agent_poll). Every
 * card has a deadline; when it passes unanswered the card expires and the
 * host falls back to the tool's own prompt on the computer, so nothing ever
 * waits on the keyboard.
 *
 * Independent of hardware and of the transport. Not thread-safe: the
 * firmware calls everything here with one lock held. Times are milliseconds
 * from any monotonic clock.
 */
#ifndef KB_AGENT_H
#define KB_AGENT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define KB_AGENT_MAX_CARDS   4
#define KB_AGENT_MAX_OPTIONS 4
/* Field sizes in bytes, including the terminating NUL. */
#define KB_AGENT_TITLE_MAX  64
#define KB_AGENT_DETAIL_MAX 48
#define KB_AGENT_BODY_MAX   384
#define KB_AGENT_OPTION_MAX 24
#define KB_AGENT_INFO_MAX   256

#define KB_AGENT_TIMEOUT_DEFAULT_S 60u
#define KB_AGENT_TIMEOUT_MAX_S     600u
/* An answered, dismissed or expired card waits this long for its poll. */
#define KB_AGENT_KEEP_MS 60000u

enum kb_agent_kind {
    KB_AGENT_NOTIFY = 0,  /* information only; no answer */
    KB_AGENT_APPROVE = 1, /* allow / deny style buttons: option 0 allows, the last denies */
    KB_AGENT_CHOICE = 2,  /* pick one of 2-4 options */
};

enum kb_agent_source {
    KB_AGENT_SRC_OTHER = 0,
    KB_AGENT_SRC_CLAUDE = 1,
    KB_AGENT_SRC_CODEX = 2,
    KB_AGENT_SRC_ANTIGRAVITY = 3,
    KB_AGENT_SRC_COUNT
};

/* agent_text fields */
enum kb_agent_field {
    KB_AGENT_FIELD_TITLE = 0,
    KB_AGENT_FIELD_DETAIL = 1, /* one line under the source: project, tool */
    KB_AGENT_FIELD_BODY = 2,   /* the command, file or question; wrapped and scrollable */
    KB_AGENT_FIELD_OPTION0 = 3, /* options 0-3 are fields 3-6 */
    KB_AGENT_FIELD_INFO = 7,    /* details behind a tap: "Label: value" lines */
};

/* Card flags */
#define KB_AGENT_FLAG_DANGER 0x01u /* draw the request in warning colours */
#define KB_AGENT_FLAG_MONO   0x02u /* the body is code (a command, a path) */

enum kb_agent_state {
    KB_AGENT_STATE_NONE = 0,      /* no such card (never shown, or already polled) */
    KB_AGENT_STATE_WAITING = 1,   /* on the screen, unanswered */
    KB_AGENT_STATE_ANSWERED = 2,  /* choice holds the option picked */
    KB_AGENT_STATE_DISMISSED = 3, /* the user sent it back to the computer */
    KB_AGENT_STATE_EXPIRED = 4,   /* the deadline passed */
};

struct kb_agent_card {
    bool used;
    uint16_t id;
    uint8_t source;
    uint8_t kind;
    uint8_t flags;
    uint8_t option_count;
    uint8_t selected; /* the option picked first (knob and OK) */
    uint8_t state;
    uint8_t choice;
    uint16_t timeout_s;
    uint32_t shown_ms;
    uint32_t deadline_ms;
    uint32_t done_ms;
    bool snoozed; /* the user put it back in the Inbox for later; still waiting */
    char title[KB_AGENT_TITLE_MAX];
    char detail[KB_AGENT_DETAIL_MAX];
    char body[KB_AGENT_BODY_MAX];
    char options[KB_AGENT_MAX_OPTIONS][KB_AGENT_OPTION_MAX];
    char info[KB_AGENT_INFO_MAX];
};

struct kb_agent {
    bool enabled;
    bool staging_open;
    struct kb_agent_card staging;
    struct kb_agent_card cards[KB_AGENT_MAX_CARDS];
    uint32_t generation; /* bumped on every change the screen should see */
};

void kb_agent_init(struct kb_agent *a);

/*
 * Start uploading card id (any value but 0xFFFF). Replaces any card being
 * uploaded. -EINVAL for a bad kind, source, option count or selection, or a
 * timeout over KB_AGENT_TIMEOUT_MAX_S (0 means the default).
 */
int kb_agent_begin(struct kb_agent *a, uint16_t id, uint8_t source, uint8_t kind, uint8_t flags,
                   uint16_t timeout_s, uint8_t option_count, uint8_t selected);
/*
 * Write len bytes at offset into a field of the card being uploaded.
 * -ENOENT if id isn't the card being uploaded, -EINVAL for an unknown field
 * or an option past option_count, -ERANGE if the text would not leave room
 * for the NUL.
 */
int kb_agent_text(struct kb_agent *a, uint16_t id, uint8_t field, uint16_t offset,
                  const uint8_t *data, size_t len);
/*
 * Put the uploaded card on the screen (replacing a card with the same id).
 * -ENOENT if id isn't the card being uploaded, -EINVAL if it has no title or
 * an option is empty, -EPERM while cards are switched off, -EBUSY if the
 * queue is full of unanswered decisions (notifications make room).
 */
int kb_agent_show(struct kb_agent *a, uint16_t id, uint32_t now_ms);
/*
 * The card's state and, once answered, the option picked. A final state
 * (answered, dismissed, expired) is reported once; the card is then freed.
 */
uint8_t kb_agent_poll(struct kb_agent *a, uint16_t id, uint8_t *choice);
/* Take a card off the screen (answered on the computer). -ENOENT if unknown. */
int kb_agent_cancel(struct kb_agent *a, uint16_t id);
/* Expire cards past their deadline and drop final ones nobody polled. */
void kb_agent_tick(struct kb_agent *a, uint32_t now_ms);
/* Switch cards on or off; off clears every card. */
void kb_agent_set_enabled(struct kb_agent *a, bool enabled);

/* The oldest unanswered approval or question not put off for later, or NULL. */
const struct kb_agent_card *kb_agent_front(const struct kb_agent *a);
/* The newest notification still on the screen, or NULL. */
const struct kb_agent_card *kb_agent_newest_notify(const struct kb_agent *a);
/* How many approvals and questions wait for an answer. */
uint8_t kb_agent_pending(const struct kb_agent *a);
/* The user picked an option (-EINVAL if out of range, -ENOENT if not waiting). */
int kb_agent_answer(struct kb_agent *a, uint16_t id, uint8_t choice, uint32_t now_ms);
/* The user sent the card back to the computer. */
int kb_agent_dismiss(struct kb_agent *a, uint16_t id, uint32_t now_ms);
/*
 * Put a waiting approval or question off for later (it stays in the Inbox
 * and keeps its deadline), or bring it back. -ENOENT if not waiting.
 */
int kb_agent_snooze(struct kb_agent *a, uint16_t id, bool snoozed);
/* A card by id, or NULL. */
const struct kb_agent_card *kb_agent_find(const struct kb_agent *a, uint16_t id);

const char *kb_agent_source_name(uint8_t source);

#endif /* KB_AGENT_H */
