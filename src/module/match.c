#include "match.h"

static int clampi(int v, int lo, int hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

static int finite_hp(float v) {
    /* No libm: reject NaN/Inf via IEEE compare, and the published range. */
    if (v != v) return 0;
    if (v < 0.0f || v > HW_HP_ABS_MAX) return 0;
    return 1;
}

static int valid_ko(unsigned v) { return v <= (unsigned)HW_KO_MAX; }
static int valid_rupee(unsigned v) { return v <= (unsigned)HW_RUPEE_MAX; }

/* Timer raw is unconfirmed (unit unknown). Accept a generous range so a
 * frames or seconds clock can be considered; confirmation is separate. */
static int valid_timer(unsigned v) { return v <= 216000u; } /* 60 min at 60 fps */

void match_init(MatchState *s) {
    unsigned char *p = (unsigned char *)s;
    unsigned n;
    for (n = 0; n < sizeof *s; n++) p[n] = 0;
    s->special_max = HW_SPECIAL_STOCKS;
    s->magic_max = 1;
    s->hp_max = HW_HP_CHEAT_CAP;
}

static void pick_hp(float *cur, float *maxv, int n, const float *v) {
    int i, j, equal;
    float lo, hi;
    if (n <= 0) return;
    if (n == 1) {
        *cur = v[0];
        *maxv = (v[0] > 0.0f && v[0] <= HW_HP_CHEAT_CAP) ? HW_HP_CHEAT_CAP : v[0];
        if (*maxv < *cur) *maxv = *cur;
        if (*maxv < 1.0f) *maxv = HW_HP_CHEAT_CAP;
        return;
    }
    lo = hi = v[0];
    for (i = 1; i < n; i++) {
        if (v[i] < lo) lo = v[i];
        if (v[i] > hi) hi = v[i];
    }
    /* Two copies of max and a lower current, or two copies of current and a higher max. */
    if (n == 3) {
        /* Count how many sit at lo / hi. */
        int nlo = 0, nhi = 0;
        for (i = 0; i < n; i++) {
            if (v[i] == lo) nlo++;
            if (v[i] == hi) nhi++;
        }
        if (lo < hi && nhi >= 2) {
            *cur = lo;
            *maxv = hi;
            return;
        }
        if (lo < hi && nlo >= 2) {
            *cur = lo;
            *maxv = hi;
            return;
        }
    }
    equal = 1;
    for (i = 1; i < n; i++)
        if (v[i] != v[0]) equal = 0;
    if (equal) {
        *cur = v[0];
        *maxv = (v[0] > 0.0f && v[0] <= HW_HP_CHEAT_CAP) ? HW_HP_CHEAT_CAP : v[0];
        if (*maxv < *cur) *maxv = *cur;
        if (*maxv < 1.0f) *maxv = HW_HP_CHEAT_CAP;
        return;
    }
    *cur = lo;
    *maxv = hi;
    if (*maxv < 1.0f) *maxv = HW_HP_CHEAT_CAP;
    (void)j;
}

static void unpack_u8_pair(unsigned raw, int fallback_max, int *cur, int *maxv) {
    int lo = (int)(raw & 0xFFu);
    int hi = (int)((raw >> 8) & 0xFFu);
    if (hi == 0 && lo == 0) {
        *cur = 0;
        *maxv = fallback_max;
        return;
    }
    if (hi == 0) {
        *cur = lo;
        *maxv = fallback_max;
        if (*cur > *maxv) *maxv = *cur;
        return;
    }
    /* Preferred: low = current, high = max (0x0303, 0x0101). */
    if (lo <= hi && hi <= 8) {
        *cur = lo;
        *maxv = hi;
        return;
    }
    if (hi <= lo && lo <= 8) {
        *cur = hi;
        *maxv = lo;
        return;
    }
    *cur = lo;
    *maxv = hi > 0 ? hi : fallback_max;
    if (*cur > *maxv) *maxv = *cur;
}

static int pick_kos(int a_ok, unsigned a, int b_ok, unsigned b, int c_ok, unsigned c,
                    int have_prev, int prev) {
    unsigned cand[3];
    int ok[3];
    int i, best, best_ok;
    ok[0] = c_ok && valid_ko(c);
    cand[0] = c; /* session-object copy, preferred */
    ok[1] = a_ok && valid_ko(a);
    cand[1] = a;
    ok[2] = b_ok && valid_ko(b);
    cand[2] = b;
    best = -1;
    best_ok = 0;
    if (have_prev) {
        /* Prefer a copy that stayed the same or rose (in-match). */
        for (i = 0; i < 3; i++) {
            if (!ok[i]) continue;
            if ((int)cand[i] >= prev) {
                if (!best_ok || (int)cand[i] == prev || i < best) {
                    best = (int)cand[i];
                    best_ok = 1;
                    if ((int)cand[i] == prev || (int)cand[i] > prev)
                        return best;
                }
            }
        }
        if (best_ok) return best;
    }
    for (i = 0; i < 3; i++) {
        if (ok[i]) return (int)cand[i];
    }
    return -1;
}

static void layout_digits(int value, int width, int *n_out, int *digits, int *show, int *xs,
                          int digit_w, int gap, int anchor, int center) {
    int n = 1;
    int tmp = value < 0 ? 0 : value;
    int i, total, left, v;
    int buf[8];
    if (tmp == 0) {
        n = 1;
        buf[0] = 0;
    } else {
        n = 0;
        v = tmp;
        while (v > 0 && n < width) {
            buf[n++] = v % 10;
            v /= 10;
        }
        /* buf is least-significant first; reverse into digits[0] = leftmost. */
        for (i = 0; i < n / 2; i++) {
            int t = buf[i];
            buf[i] = buf[n - 1 - i];
            buf[n - 1 - i] = t;
        }
    }
    *n_out = n;
    total = n * digit_w + (n > 0 ? (n - 1) * gap : 0);
    left = center ? (anchor - total / 2) : anchor;
    for (i = 0; i < width; i++) {
        if (i < n) {
            digits[i] = buf[i];
            show[i] = 1;
            xs[i] = left + i * (digit_w + gap);
        } else {
            digits[i] = 0;
            show[i] = 0;
            xs[i] = 0;
        }
    }
}

static void reset_match_session(MatchState *s) {
    s->special_was_full = 0;
    s->chime = 0;
    s->chime_ticks = 0;
    /* Keep last-known HP/magic/special; the new match will overwrite. */
}

void match_sample(MatchState *s,
                  int hp_a_ok, float hp_a,
                  int hp_b_ok, float hp_b,
                  int hp_c_ok, float hp_c,
                  int magic_ok, unsigned magic_raw,
                  int special_ok, unsigned special_raw,
                  int kos_a_ok, unsigned kos_a,
                  int kos_b_ok, unsigned kos_b,
                  int kos_c_ok, unsigned kos_c,
                  int rupees_ok, unsigned rupees,
                  int timer_ok_in, unsigned timer_raw,
                  int chime_on,
                  int ko_digit_w, int ko_digit_gap, int ko_center_x,
                  int rupee_digit_w, int rupee_digit_gap, int rupee_left_x) {
    float hv[3];
    int hn = 0;
    int live = 0;
    int ko_picked;
    int cur, maxv;
    int reset = 0;

    if (ko_digit_w <= 0) ko_digit_w = 140;
    if (rupee_digit_w <= 0) rupee_digit_w = 44;

    /* ---- HP ---- */
    if (hp_a_ok && finite_hp(hp_a)) hv[hn++] = hp_a;
    if (hp_b_ok && finite_hp(hp_b)) hv[hn++] = hp_b;
    if (hp_c_ok && finite_hp(hp_c)) hv[hn++] = hp_c;
    if (hn > 0) {
        float curf = 0.0f, maxf = HW_HP_CHEAT_CAP;
        pick_hp(&curf, &maxf, hn, hv);
        s->hp = curf;
        s->hp_max = maxf;
        s->have_hp = 1;
        if (s->hp_max < 1.0f) s->hp_max = HW_HP_CHEAT_CAP;
        {
            /* halves = round(20 * hp / max), 0..20 */
            float q = s->hp / s->hp_max;
            int halves;
            if (q < 0.0f) q = 0.0f;
            if (q > 1.0f) q = 1.0f;
            halves = (int)(q * (float)HW_HEART_HALVES + 0.5f);
            s->hp_halves = clampi(halves, 0, HW_HEART_HALVES);
        }
        live = 1;
    }

    /* ---- magic ---- */
    if (magic_ok) {
        unpack_u8_pair(magic_raw, 1, &cur, &maxv);
        s->magic = cur;
        s->magic_max = maxv > 0 ? maxv : 1;
        s->have_magic = 1;
        live = 1;
    }

    /* ---- special ---- */
    if (special_ok) {
        unpack_u8_pair(special_raw, HW_SPECIAL_STOCKS, &cur, &maxv);
        if (maxv > HW_SPECIAL_STOCKS * 2) {
            /* Unlikely packing; fall back to 3 stocks from the low nibble. */
            cur = (int)(special_raw & 0x7u);
            maxv = HW_SPECIAL_STOCKS;
        }
        s->special_stocks = clampi(cur, 0, maxv);
        s->special_max = maxv > 0 ? maxv : HW_SPECIAL_STOCKS;
        s->special_full = (s->special_stocks >= s->special_max && s->special_max > 0) ? 1 : 0;
        if (s->special_full && !s->special_was_full && chime_on) {
            s->chime = 1;
            s->chime_ticks = HW_CHIME_TICKS;
        }
        s->special_was_full = s->special_full;
        s->have_magic = s->have_magic; /* keep */
        live = 1;
    } else {
        s->special_full = 0;
    }
    if (s->chime_ticks > 0) {
        s->chime_ticks -= 1;
        if (s->chime_ticks == 0) s->chime = 0;
    } else {
        s->chime = 0;
    }
    if (!chime_on) {
        s->chime = 0;
        s->chime_ticks = 0;
    }

    /* ---- KOs ---- */
    ko_picked = pick_kos(kos_a_ok, kos_a, kos_b_ok, kos_b, kos_c_ok, kos_c,
                         s->have_kos, s->prev_kos);
    if (ko_picked >= 0) {
        if (s->have_kos) {
            /* A drop of more than a tiny glitch, or a collapse to 0 from a real count,
             * starts a new match. */
            if ((ko_picked == 0 && s->prev_kos >= 5) ||
                (ko_picked + 10 < s->prev_kos && ko_picked < s->prev_kos / 2)) {
                reset = 1;
            }
        }
        s->kos = ko_picked;
        s->prev_kos = ko_picked;
        s->have_kos = 1;
        live = 1;
    }

    /* ---- rupees ---- */
    if (rupees_ok && valid_rupee(rupees)) {
        s->rupees = (int)rupees;
        s->have_rupees = 1;
        /* A wallet alone on the title screen is not enough to leave waiting. */
    }

    /* ---- timer (LIKELY; hidden until the unit is confirmed) ---- */
    if (timer_ok_in && valid_timer(timer_raw)) {
        if (s->have_timer) {
            if (timer_raw + 30u < s->prev_timer_raw && s->prev_timer_raw > 40u) {
                reset = 1;
                s->timer_acc_n = 0;
                s->timer_acc_delta = 0;
                /* Keep a confirmed unit so a new match clock can show again quickly. */
            } else if (timer_raw >= s->prev_timer_raw) {
                unsigned d = timer_raw - s->prev_timer_raw;
                s->timer_acc_n += 1;
                s->timer_acc_delta += d;
                if (s->timer_unit == HW_TIMER_UNKNOWN && s->timer_acc_n >= 120) {
                    /* ~2 seconds of samples at 60 Hz. */
                    unsigned dlt = s->timer_acc_delta;
                    if (dlt == 0) {
                        /* Stuck value: not a running clock. Stay hidden and keep watching. */
                        s->timer_acc_n = 0;
                        s->timer_acc_delta = 0;
                    } else if (dlt <= 6) {
                        s->timer_unit = HW_TIMER_SECONDS;
                    } else if (dlt >= 40 && dlt <= 200) {
                        s->timer_unit = HW_TIMER_FRAMES60;
                    } else {
                        /* Not clock-like; start over. */
                        s->timer_acc_n = 0;
                        s->timer_acc_delta = 0;
                    }
                }
            }
        }
        s->prev_timer_raw = timer_raw;
        s->have_timer = 1;
        if (s->timer_unit == HW_TIMER_SECONDS) {
            s->timer_sec = (int)timer_raw;
            s->timer_ok = 1;
        } else if (s->timer_unit == HW_TIMER_FRAMES60) {
            s->timer_sec = (int)(timer_raw / 60u);
            s->timer_ok = 1;
        } else {
            s->timer_ok = 0;
            s->timer_sec = 0;
        }
        if (s->timer_ok) {
            int sec = s->timer_sec;
            int minutes = (sec / 60) % 60;
            int secs = sec % 60;
            int hours = sec / 3600;
            int mm = sec / 60;
            /* Analog face reads mm:ss as a 12-hour clock (22:14 -> 10:14). */
            (void)hours;
            s->timer_min_deg = secs * 6;
            s->timer_hour_deg = ((minutes % 12) * 30) + secs / 2;
            if (mm > 99) mm = 99;
            s->clock_h_d0 = mm / 10;
            s->clock_h_d1 = mm % 10;
            s->clock_m_d0 = secs / 10;
            s->clock_m_d1 = secs % 10;
        }
    }

    if (reset) reset_match_session(s);

    /* ---- in-match / waiting ---- */
    if (live) {
        s->in_match = 1;
        s->miss_ticks = 0;
    } else if (s->in_match) {
        s->miss_ticks += 1;
        if (s->miss_ticks >= HW_WAIT_TICKS) {
            s->in_match = 0;
            s->timer_ok = 0;
        }
    }

    /* ---- layouts (only meaningful in-match, but always computed) ---- */
    layout_digits(s->have_kos ? s->kos : 0, HW_KO_DIGITS, &s->kos_n, s->kos_d, s->kos_show,
                  s->kos_x, ko_digit_w, ko_digit_gap, ko_center_x, 1);
    if (!s->in_match || !s->have_kos) {
        int i;
        for (i = 0; i < HW_KO_DIGITS; i++) s->kos_show[i] = 0;
        s->sword_l_x = 0;
        s->sword_r_x = 0;
    } else if (s->kos_n > 0) {
        s->sword_l_x = s->kos_x[0] - 190;
        s->sword_r_x = s->kos_x[s->kos_n - 1] + ko_digit_w - 20;
    }

    layout_digits(s->have_rupees ? s->rupees : 0, 8, &s->rupee_n, s->rupee_d, s->rupee_show,
                  s->rupee_x, rupee_digit_w, rupee_digit_gap, rupee_left_x, 0);
    /* Thousands comma: for 4+ digits, insert a gap after the first (n-3) digits.
     * We keep a compact layout and place a comma between groups. */
    s->rupee_comma = 0;
    s->rupee_comma_x = 0;
    if (s->in_match && s->have_rupees && s->rupee_n >= 4) {
        int group = s->rupee_n - 3;
        int after = s->rupee_x[group - 1] + rupee_digit_w;
        int shift = rupee_digit_w / 3 + 2;
        int i;
        s->rupee_comma = 1;
        s->rupee_comma_x = after - 4;
        for (i = group; i < s->rupee_n; i++) s->rupee_x[i] += shift;
    }
    if (!s->in_match || !s->have_rupees) {
        int i;
        for (i = 0; i < 8; i++) s->rupee_show[i] = 0;
        s->rupee_comma = 0;
    }
    if (!s->in_match || !s->timer_ok) {
        s->timer_ok = s->in_match ? s->timer_ok : 0;
    }
}
