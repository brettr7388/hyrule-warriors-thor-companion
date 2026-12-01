#include "match.h"
#include <stdio.h>
#include <stdlib.h>

static int fails;

static void expect(int cond, const char *msg) {
    if (!cond) {
        fprintf(stderr, "FAIL: %s\n", msg);
        fails++;
    }
}

static void expect_i(int got, int want, const char *msg) {
    if (got != want) {
        fprintf(stderr, "FAIL: %s (got %d want %d)\n", msg, got, want);
        fails++;
    }
}

static void expect_f(float got, float want, const char *msg) {
    float d = got - want;
    if (d < 0) d = -d;
    if (d > 0.01f) {
        fprintf(stderr, "FAIL: %s (got %f want %f)\n", msg, (double)got, (double)want);
        fails++;
    }
}

static void feed(MatchState *s,
                 int ha, float a, int hb, float b, int hc, float c,
                 int mok, unsigned mag, int sok, unsigned sp,
                 int ka, unsigned kos_a, int kb, unsigned kos_b, int kc, unsigned kos_c,
                 int rok, unsigned rupees, int tok, unsigned timer, int chime) {
    match_sample(s, ha, a, hb, b, hc, c, mok, mag, sok, sp,
                 ka, kos_a, kb, kos_b, kc, kos_c, rok, rupees, tok, timer,
                 chime, 140, -8, 620, 44, 2, 140);
}

static void test_hp_fraction(void) {
    MatchState s;
    match_init(&s);
    /* Current 3744, max 4800, display copy 3744 → 8.5 / 10 hearts? 
     * 3744/4800 = 0.78 → 0.78*20 = 15.6 → round 16 halves = 8.0 hearts.
     * For 8.5 we want 17/20 = 0.85, hp = 4080. For 7.8... let's use 3600/4800=0.75 → 15 halves = 7.5 */
    feed(&s, 1, 3600.f, 1, 4800.f, 1, 3600.f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_f(s.hp, 3600.f, "hp current");
    expect_f(s.hp_max, 4800.f, "hp max");
    expect_i(s.hp_halves, 15, "7.5 hearts from 3600/4800");
    expect_i(s.in_match, 1, "in match from HP");

    /* Full: all 4800 */
    feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.hp_halves, 20, "full 10 hearts");

    /* Low: 960/4800 = 0.2 → 4 halves = 2.0 hearts */
    feed(&s, 1, 960.f, 1, 4800.f, 1, 960.f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.hp_halves, 4, "2.0 hearts from 960/4800");

    /* Half step: 240/4800 = 0.05 → 1 half = 0.5 hearts */
    feed(&s, 1, 240.f, 1, 4800.f, 1, 240.f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.hp_halves, 1, "0.5 heart");

    /* Empty */
    feed(&s, 1, 0.f, 1, 4800.f, 1, 0.f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.hp_halves, 0, "0 hearts");

    /* Single float at 4800 scale, no max neighbour: treat cap as 4800 */
    match_init(&s);
    feed(&s, 1, 2400.f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.hp_halves, 10, "single 2400 / fallback 4800 = 5 hearts");

    /* Out of range is ignored; last good held, still in match until timeout */
    feed(&s, 1, 2400.f, 1, 4800.f, 1, 2400.f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    feed(&s, 1, -8.f, 1, 99e9f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.hp_halves, 10, "held last good halves on a bad sample");
    expect_i(s.in_match, 1, "still in match on one bad sample");
}

static void test_magic_special(void) {
    MatchState s;
    match_init(&s);
    feed(&s, 0, 0, 0, 0, 0, 0, 1, 0x0101, 1, 0x0203, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.magic, 1, "magic current from 0x0101");
    expect_i(s.magic_max, 1, "magic max from 0x0101");
    expect_i(s.special_stocks, 2, "special current from 0x0203");
    expect_i(s.special_max, 3, "special max from 0x0203");
    expect_i(s.special_full, 0, "not full at 2/3");

    feed(&s, 0, 0, 0, 0, 0, 0, 1, 0x0101, 1, 0x0303, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.special_stocks, 3, "special 3/3");
    expect_i(s.special_full, 1, "full at 3/3");
    expect_i(s.chime, 1, "chime on rising edge to full");

    /* Stays full: no retrigger after ticks expire */
    {
        int i;
        for (i = 0; i < HW_CHIME_TICKS + 2; i++)
            feed(&s, 0, 0, 0, 0, 0, 0, 1, 0x0101, 1, 0x0303, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    }
    expect_i(s.chime, 0, "chime expires");
    expect_i(s.special_full, 1, "still full after chime expires");

    /* Mute: rising edge does not chime */
    match_init(&s);
    feed(&s, 0, 0, 0, 0, 0, 0, 1, 0x0001, 1, 0x0002, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    feed(&s, 0, 0, 0, 0, 0, 0, 1, 0x0001, 1, 0x0303, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    expect_i(s.special_full, 1, "full when muted");
    expect_i(s.chime, 0, "muted chime stays off");
}

static void test_kos_and_reset(void) {
    MatchState s;
    match_init(&s);
    /* Only copy C lives */
    feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 0, 0, 0, 0, 0, 0, 1, 724, 0, 0, 0, 0, 1);
    expect_i(s.kos, 724, "session KO copy C");
    expect_i(s.kos_n, 3, "three KO digits");
    expect_i(s.kos_d[0], 7, "hundreds");
    expect_i(s.kos_d[1], 2, "tens");
    expect_i(s.kos_d[2], 4, "ones");
    expect_i(s.kos_show[0] && s.kos_show[1] && s.kos_show[2] && !s.kos_show[3], 1, "three show flags");

    /* Copy A also published, different; prefer C if it is not falling behind */
    feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 0, 0, 1, 10, 0, 0, 1, 800, 0, 0, 0, 0, 1);
    expect_i(s.kos, 800, "prefer rising session copy");

    /* Drop to 0 from a real count: new match, chime latch cleared */
    feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 1, 0x0303, 0, 0, 0, 0, 1, 800, 0, 0, 0, 0, 1);
    expect_i(s.special_full, 1, "special full before reset");
    feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 1, 0x0000, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1);
    expect_i(s.kos, 0, "KOs reset to 0");
    expect_i(s.special_was_full, 0, "special edge latch cleared on match reset");
}

static void test_rupees_comma(void) {
    MatchState s;
    match_init(&s);
    feed(&s, 1, 100.f, 1, 4800.f, 1, 100.f, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1860, 0, 0, 1);
    expect_i(s.rupees, 1860, "rupees held");
    expect_i(s.rupee_n, 4, "four rupee digits");
    expect_i(s.rupee_d[0], 1, "thousands");
    expect_i(s.rupee_d[1], 8, "hundreds");
    expect_i(s.rupee_d[2], 6, "tens");
    expect_i(s.rupee_d[3], 0, "ones");
    expect_i(s.rupee_comma, 1, "comma for 1,860");
    expect(s.rupee_comma_x > 0, "comma has an x");
}

static void test_timer_hidden_until_confirmed(void) {
    MatchState s;
    int i;
    match_init(&s);
    /* Static zero is not a clock. */
    for (i = 0; i < 200; i++)
        feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0, 1);
    expect_i(s.timer_ok, 0, "timer hidden when stuck at 0");

    /* Seconds clock: +1 every 60 samples, starting at 60 (one minute). */
    match_init(&s);
    {
        unsigned t = 60;
        for (i = 0; i < 130; i++) {
            if (i && (i % 60) == 0) t += 1;
            feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, t, 1);
        }
    }
    expect_i(s.timer_unit, HW_TIMER_SECONDS, "seconds unit after 2s of +1/s");
    expect_i(s.timer_ok, 1, "timer shown once unit is known");
    expect_i(s.timer_sec, 62, "timer seconds 60 + 2");
    expect_i(s.clock_h_d0, 0, "01:xx minutes tens");
    expect_i(s.clock_h_d1, 1, "01:xx minutes ones");

    /* Frames clock: +1 every sample. 120 samples from 0 → raw 120, unit frames, 2 seconds. */
    match_init(&s);
    for (i = 0; i < 130; i++)
        feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, (unsigned)i, 1);
    expect_i(s.timer_unit, HW_TIMER_FRAMES60, "frames unit after 2s of +1/tick");
    expect_i(s.timer_ok, 1, "timer shown for frames clock");
    expect_i(s.timer_sec, 129 / 60, "frames converted to seconds");

    /* A large drop resets the match and keeps the unit. */
    feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 1, 0x0303, 0, 0, 0, 0, 1, 50, 0, 0, 1, 0, 1);
    expect_i(s.special_was_full, 0, "timer reset also clears special latch");
}

static void test_waiting(void) {
    MatchState s;
    int i;
    match_init(&s);
    expect_i(s.in_match, 0, "starts waiting");
    feed(&s, 1, 4800.f, 1, 4800.f, 1, 4800.f, 0, 0, 0, 0, 0, 0, 0, 0, 1, 10, 0, 0, 0, 0, 1);
    expect_i(s.in_match, 1, "enters match");
    for (i = 0; i < HW_WAIT_TICKS - 1; i++)
        feed(&s, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.in_match, 1, "holds match through brief dropout");
    feed(&s, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
    expect_i(s.in_match, 0, "returns to waiting after timeout");
    expect_i(s.timer_ok, 0, "timer hidden while waiting");
    expect_i(s.kos_show[0], 0, "KO digits hidden while waiting");
}

int main(void) {
    test_hp_fraction();
    test_magic_special();
    test_kos_and_reset();
    test_rupees_comma();
    test_timer_hidden_until_confirmed();
    test_waiting();
    if (fails) {
        fprintf(stderr, "%d failure(s)\n", fails);
        return 1;
    }
    puts("match_test: all passed");
    return 0;
}
