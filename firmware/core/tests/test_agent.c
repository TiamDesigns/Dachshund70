#include "kb/agent.h"
#include "kb_test.h"

#include <errno.h>
#include <string.h>

static struct kb_agent a;

static void put(uint16_t id, uint8_t field, const char *text)
{
    KB_CHECK_EQ(kb_agent_text(&a, id, field, 0, (const uint8_t *)text, strlen(text)), 0);
}

static int show_approval(uint16_t id, uint32_t now, uint16_t timeout)
{
    KB_CHECK_EQ(kb_agent_begin(&a, id, KB_AGENT_SRC_CLAUDE, KB_AGENT_APPROVE, 0, timeout, 2, 0), 0);
    put(id, KB_AGENT_FIELD_TITLE, "Run?");
    put(id, KB_AGENT_FIELD_OPTION0, "Allow");
    put(id, KB_AGENT_FIELD_OPTION0 + 1, "Deny");
    return kb_agent_show(&a, id, now);
}

static int show_notify(uint16_t id, uint32_t now)
{
    KB_CHECK_EQ(kb_agent_begin(&a, id, KB_AGENT_SRC_CODEX, KB_AGENT_NOTIFY, 0, 5, 0, 0), 0);
    put(id, KB_AGENT_FIELD_TITLE, "Done");
    return kb_agent_show(&a, id, now);
}

static void test_answer_flow(void)
{
    uint8_t choice;
    kb_agent_init(&a);
    KB_CHECK_EQ(kb_agent_poll(&a, 1, &choice), KB_AGENT_STATE_NONE);
    KB_CHECK_EQ(show_approval(1, 100, 0), 0);
    KB_CHECK_EQ(a.cards[0].deadline_ms, 100 + KB_AGENT_TIMEOUT_DEFAULT_S * 1000);
    KB_CHECK_EQ(kb_agent_pending(&a), 1);
    KB_CHECK(kb_agent_front(&a) != NULL);
    KB_CHECK_EQ(kb_agent_front(&a)->id, 1);
    KB_CHECK_EQ(kb_agent_poll(&a, 1, &choice), KB_AGENT_STATE_WAITING);
    KB_CHECK_EQ(kb_agent_answer(&a, 1, 2, 200), -EINVAL);
    KB_CHECK_EQ(kb_agent_answer(&a, 1, 0, 200), 0);
    KB_CHECK_EQ(kb_agent_answer(&a, 1, 1, 200), -ENOENT); /* only once */
    KB_CHECK(kb_agent_front(&a) == NULL);
    KB_CHECK_EQ(kb_agent_poll(&a, 1, &choice), KB_AGENT_STATE_ANSWERED);
    KB_CHECK_EQ(choice, 0);
    KB_CHECK_EQ(kb_agent_poll(&a, 1, &choice), KB_AGENT_STATE_NONE);
}

static void test_expiry_and_cleanup(void)
{
    uint8_t choice;
    kb_agent_init(&a);
    KB_CHECK_EQ(show_approval(1, 0, 10), 0);
    kb_agent_tick(&a, 9999);
    KB_CHECK_EQ(kb_agent_poll(&a, 1, &choice), KB_AGENT_STATE_WAITING);
    kb_agent_tick(&a, 10000);
    KB_CHECK(kb_agent_front(&a) == NULL);
    /* Unpolled final cards go after KB_AGENT_KEEP_MS. */
    kb_agent_tick(&a, 10000 + KB_AGENT_KEEP_MS);
    KB_CHECK_EQ(kb_agent_poll(&a, 1, &choice), KB_AGENT_STATE_NONE);

    /* Clock wrap */
    KB_CHECK_EQ(show_approval(2, 0xFFFFF000u, 10), 0);
    kb_agent_tick(&a, 0x00000010u);
    KB_CHECK_EQ(kb_agent_poll(&a, 2, &choice), KB_AGENT_STATE_WAITING);
    kb_agent_tick(&a, 0xFFFFF000u + 10000u);
    KB_CHECK_EQ(kb_agent_poll(&a, 2, &choice), KB_AGENT_STATE_EXPIRED);

    /* A notification just goes. */
    KB_CHECK_EQ(show_notify(3, 0), 0);
    KB_CHECK(kb_agent_newest_notify(&a) != NULL);
    kb_agent_tick(&a, 5000);
    KB_CHECK(kb_agent_newest_notify(&a) == NULL);
}

static void test_queue_and_replace(void)
{
    uint8_t choice;
    kb_agent_init(&a);
    for (uint16_t i = 0; i < KB_AGENT_MAX_CARDS; i++) {
        KB_CHECK_EQ(show_approval(i, i, 60), 0);
    }
    KB_CHECK_EQ(kb_agent_pending(&a), KB_AGENT_MAX_CARDS);
    KB_CHECK_EQ(show_approval(99, 50, 60), -EBUSY);
    /* Same id replaces */
    KB_CHECK_EQ(show_approval(2, 60, 60), 0);
    KB_CHECK_EQ(kb_agent_pending(&a), KB_AGENT_MAX_CARDS);
    KB_CHECK_EQ(kb_agent_front(&a)->id, 0); /* oldest first */
    /* A final card makes room once answered */
    KB_CHECK_EQ(kb_agent_answer(&a, 0, 0, 70), 0);
    KB_CHECK_EQ(show_approval(99, 80, 60), 0);
    KB_CHECK_EQ(kb_agent_poll(&a, 0, &choice), KB_AGENT_STATE_NONE); /* evicted */

    /* Notifications are evicted before anything else */
    kb_agent_init(&a);
    KB_CHECK_EQ(show_notify(10, 0), 0);
    for (uint16_t i = 0; i < KB_AGENT_MAX_CARDS - 1; i++) {
        KB_CHECK_EQ(show_approval(i, 1, 60), 0);
    }
    KB_CHECK_EQ(show_approval(50, 2, 60), 0);
    KB_CHECK(kb_agent_newest_notify(&a) == NULL);
}

static void test_text_rules(void)
{
    kb_agent_init(&a);
    KB_CHECK_EQ(kb_agent_text(&a, 1, 0, 0, (const uint8_t *)"x", 1), -ENOENT);
    KB_CHECK_EQ(kb_agent_begin(&a, 1, 0, KB_AGENT_CHOICE, KB_AGENT_FLAG_MONO, 0, 3, 2), 0);
    const uint8_t ctl[] = {'a', 0x07, '\n', 'b'};
    KB_CHECK_EQ(kb_agent_text(&a, 1, KB_AGENT_FIELD_BODY, 0, ctl, sizeof(ctl)), 0);
    KB_CHECK(strcmp(a.staging.body, "a \nb") == 0);
    uint8_t big[KB_AGENT_BODY_MAX];
    memset(big, 'z', sizeof(big));
    KB_CHECK_EQ(kb_agent_text(&a, 1, KB_AGENT_FIELD_BODY, 0, big, KB_AGENT_BODY_MAX), -ERANGE);
    KB_CHECK_EQ(kb_agent_text(&a, 1, KB_AGENT_FIELD_BODY, 0, big, KB_AGENT_BODY_MAX - 1), 0);
    KB_CHECK_EQ(a.staging.body[KB_AGENT_BODY_MAX - 1], '\0');
    KB_CHECK_EQ(kb_agent_text(&a, 1, 8, 0, big, 1), -EINVAL);
    /* Details behind a tap */
    KB_CHECK_EQ(kb_agent_text(&a, 1, KB_AGENT_FIELD_INFO, 0, (const uint8_t *)"Why: tests", 10), 0);
    KB_CHECK(strcmp(a.staging.info, "Why: tests") == 0);
    KB_CHECK_EQ(kb_agent_text(&a, 1, KB_AGENT_FIELD_INFO, 0, big, KB_AGENT_INFO_MAX), -ERANGE);
    KB_CHECK_EQ(kb_agent_text(&a, 1, KB_AGENT_FIELD_OPTION0 + 3, 0, big, 1), -EINVAL);
    KB_CHECK_EQ(kb_agent_text(&a, 1, KB_AGENT_FIELD_OPTION0 + 2, 0, big, 1), 0);

    /* Cancelling the card being uploaded drops it */
    KB_CHECK_EQ(kb_agent_cancel(&a, 1), 0);
    KB_CHECK_EQ(kb_agent_show(&a, 1, 0), -ENOENT);
}

static void test_snooze(void)
{
    uint8_t choice;
    kb_agent_init(&a);
    kb_agent_set_enabled(&a, true);
    KB_CHECK_EQ(show_approval(1, 0, 60), 0);
    KB_CHECK_EQ(show_approval(2, 10, 60), 0);
    KB_CHECK_EQ(kb_agent_front(&a)->id, 1);
    /* Put off for later: the next card comes to the front, the host still sees waiting. */
    KB_CHECK_EQ(kb_agent_snooze(&a, 1, true), 0);
    KB_CHECK_EQ(kb_agent_front(&a)->id, 2);
    KB_CHECK_EQ(kb_agent_pending(&a), 2);
    KB_CHECK_EQ(kb_agent_poll(&a, 1, &choice), KB_AGENT_STATE_WAITING);
    KB_CHECK(kb_agent_find(&a, 1)->snoozed);
    KB_CHECK_EQ(kb_agent_snooze(&a, 2, true), 0);
    KB_CHECK(kb_agent_front(&a) == NULL);
    /* A snoozed card can still be answered, and still expires. */
    KB_CHECK_EQ(kb_agent_answer(&a, 1, 0, 100), 0);
    KB_CHECK_EQ(kb_agent_snooze(&a, 1, false), -ENOENT);
    kb_agent_tick(&a, 61000);
    KB_CHECK_EQ(kb_agent_poll(&a, 2, &choice), KB_AGENT_STATE_EXPIRED);
    KB_CHECK_EQ(kb_agent_snooze(&a, 99, true), -ENOENT);
    KB_CHECK(kb_agent_find(&a, 99) == NULL);
}

static void test_dismiss_and_disable(void)
{
    uint8_t choice;
    kb_agent_init(&a);
    KB_CHECK_EQ(show_approval(4, 0, 60), 0);
    KB_CHECK_EQ(kb_agent_dismiss(&a, 4, 10), 0);
    KB_CHECK_EQ(kb_agent_poll(&a, 4, &choice), KB_AGENT_STATE_DISMISSED);
    KB_CHECK_EQ(show_approval(5, 0, 60), 0);
    kb_agent_set_enabled(&a, false);
    KB_CHECK_EQ(kb_agent_poll(&a, 5, &choice), KB_AGENT_STATE_NONE);
    KB_CHECK_EQ(show_approval(6, 0, 60), -EPERM);
    KB_CHECK_EQ(strcmp(kb_agent_source_name(KB_AGENT_SRC_ANTIGRAVITY), "Antigravity"), 0);
}

int main(void)
{
    KB_RUN(test_answer_flow);
    KB_RUN(test_expiry_and_cleanup);
    KB_RUN(test_queue_and_replace);
    KB_RUN(test_text_rules);
    KB_RUN(test_snooze);
    KB_RUN(test_dismiss_and_disable);
    return KB_TEST_RESULT();
}
