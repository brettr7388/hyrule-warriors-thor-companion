/* Hyrule Warriors DE companion: scale and hold live reads, detect a new match,
 * and edge-trigger a muteable special-full chime. Freestanding C. Shared by
 * the native module and the host unit tests. Read-only: no writes. */
#ifndef HWDE_MATCH_H
#define HWDE_MATCH_H

#ifdef __cplusplus
extern "C" {
#endif

#define HW_HEART_SLOTS 10
#define HW_HEART_HALVES 20
#define HW_SPECIAL_STOCKS 3
#define HW_HP_CHEAT_CAP 4800.0f
#define HW_HP_ABS_MAX 20000.0f
#define HW_KO_MAX 999999
#define HW_RUPEE_MAX 9999999
#define HW_KO_DIGITS 5
#define HW_WAIT_TICKS 90
#define HW_CHIME_TICKS 24
#define HW_TIMER_CONFIRM 12

enum {
    HW_TIMER_UNKNOWN = 0,
    HW_TIMER_SECONDS = 1,
    HW_TIMER_FRAMES60 = 2
};

typedef struct MatchState {
    int in_match;
    int miss_ticks;

    float hp;
    float hp_max;
    int have_hp;
    int hp_halves; /* 0..20, half-heart steps across 10 hearts */

    int magic;
    int magic_max;
    int have_magic;

    int special_stocks;
    int special_max;
    int special_full;
    int special_was_full;
    int chime; /* 1 while the special-full pulse is live */
    int chime_ticks;

    int kos;
    int have_kos;
    int prev_kos;

    int rupees;
    int have_rupees;

    int timer_ok;
    int timer_unit;
    int timer_sec;
    int timer_hour_deg;
    int timer_min_deg;
    int have_timer;
    unsigned int prev_timer_raw;
    int timer_acc_n;
    unsigned int timer_acc_delta;

    /* Layout for the gold KO digits (canvas px). */
    int kos_n;
    int kos_d[HW_KO_DIGITS];
    int kos_show[HW_KO_DIGITS];
    int kos_x[HW_KO_DIGITS];

    /* Rupee and timer digit layout, published for the same image widgets. */
    int rupee_n;
    int rupee_d[8];
    int rupee_show[8];
    int rupee_x[8];
    int rupee_comma; /* 1 if a thousands comma should appear */
    int rupee_comma_x;

    int clock_h_d0, clock_h_d1, clock_m_d0, clock_m_d1;
    int sword_l_x, sword_r_x;
} MatchState;

void match_init(MatchState *s);

/* ok flags are 0 or 1. Values are ignored when the matching flag is 0.
 * chime_on is 0 or 1; the shipped module always passes 1 (no settings page).
 * digit_w / digit_gap are canvas px for the KO number; rupee_w / rupee_gap
 * for the rupee count. ko_center_x and rupee_left_x are canvas positions. */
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
                  int rupee_digit_w, int rupee_digit_gap, int rupee_left_x);

#ifdef __cplusplus
}
#endif

#endif
