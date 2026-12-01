/* Hyrule Warriors DE dual-screen module: scales declarative reads, holds the
 * last good sample, resets on a new match, and edge-triggers a muteable
 * special-full chime. Freestanding C. Read-only — never writes guest memory. */
#include "dsmod_module_abi.h"
#include "match.h"

#define TITLE_ID UINT64_C(0x0100AE00096EA000)
#define BUILD16  "815A2C19D1767896"
#define EXPORT   __attribute__((visibility("default")))

/* Must match the canvas layout in gen_assets.py / the preview renderer. */
#define KO_DIGIT_W 118
#define KO_DIGIT_GAP -8
#define KO_CENTER_X 620
#define RUPEE_DIGIT_W 48
#define RUPEE_DIGIT_GAP 0
#define RUPEE_LEFT_X 210

typedef struct Inst {
    MatchState match;
    int known_build;
} Inst;

static Inst g_inst;

static int prefix16(const char *hex, const char *want) {
    int i;
    for (i = 0; i < 16; i++) {
        char a = hex[i], b = want[i];
        if (a >= 'a' && a <= 'f') a = (char)(a - 'a' + 'A');
        if (a != b) return 0;
    }
    return 1;
}

static EdenDsmodBool supports_build(const char *build_hex) {
    if (!build_hex) return EDEN_DSMOD_FALSE;
    return prefix16(build_hex, BUILD16) ? EDEN_DSMOD_TRUE : EDEN_DSMOD_FALSE;
}

static void *create(const EdenDsmodHostApi *h, const char *config_json) {
    Inst *in = &g_inst;
    unsigned char *p = (unsigned char *)in;
    unsigned n;
    (void)config_json;
    for (n = 0; n < sizeof *in; n++) p[n] = 0;
    match_init(&in->match);
    if (h) {
        char hex[17];
        static const char hx[] = "0123456789ABCDEF";
        int i;
        for (i = 0; i < 16; i++) {
            unsigned v = h->build_id[i / 2];
            hex[i] = hx[(i & 1) ? (v & 15) : (v >> 4)];
        }
        hex[16] = 0;
        in->known_build = prefix16(hex, BUILD16);
    }
    if (h && h->log)
        h->log(h->userdata, EDEN_DSMOD_LOG_INFO,
               in->known_build ? "hwde: match module ready"
                               : "hwde: unknown build, waiting");
    return in;
}

static void destroy(void *instance) { (void)instance; }

static int ok_i(long long v, long long lo, long long hi) {
    return v >= lo && v <= hi;
}

static void publish(const EdenDsmodHostApi *h, const MatchState *s) {
    int i;
    char name[16];
    if (!h || !h->publish_i64) return;
    h->publish_i64(h->userdata, "in_match", s->in_match);
    h->publish_i64(h->userdata, "hp_halves", s->hp_halves);
    if (h->publish_f64) {
        h->publish_f64(h->userdata, "hp", (double)s->hp);
        h->publish_f64(h->userdata, "hp_max", (double)s->hp_max);
    }
    h->publish_i64(h->userdata, "magic", s->magic);
    h->publish_i64(h->userdata, "magic_max", s->magic_max);
    h->publish_i64(h->userdata, "special_stocks", s->special_stocks);
    h->publish_i64(h->userdata, "special_max", s->special_max);
    h->publish_i64(h->userdata, "special_full", s->special_full);
    h->publish_i64(h->userdata, "chime", s->chime);
    h->publish_i64(h->userdata, "kos", s->have_kos ? s->kos : 0);
    h->publish_i64(h->userdata, "rupees", s->have_rupees ? s->rupees : 0);
    h->publish_i64(h->userdata, "timer_ok", s->timer_ok);
    h->publish_i64(h->userdata, "timer_sec", s->timer_sec);
    h->publish_i64(h->userdata, "timer_hour_deg", s->timer_hour_deg);
    h->publish_i64(h->userdata, "timer_min_deg", s->timer_min_deg);
    h->publish_i64(h->userdata, "clock_h_d0", s->clock_h_d0);
    h->publish_i64(h->userdata, "clock_h_d1", s->clock_h_d1);
    h->publish_i64(h->userdata, "clock_m_d0", s->clock_m_d0);
    h->publish_i64(h->userdata, "clock_m_d1", s->clock_m_d1);
    h->publish_i64(h->userdata, "sword_l_x", s->sword_l_x);
    h->publish_i64(h->userdata, "sword_r_x", s->sword_r_x);
    h->publish_i64(h->userdata, "rupee_comma", s->rupee_comma);
    h->publish_i64(h->userdata, "rupee_comma_x", s->rupee_comma_x);
    for (i = 0; i < HW_KO_DIGITS; i++) {
        name[0] = 'k'; name[1] = 'o'; name[2] = 's'; name[3] = '_';
        name[4] = 'd'; name[5] = (char)('0' + i); name[6] = 0;
        h->publish_i64(h->userdata, name, s->kos_d[i]);
        name[4] = 's';
        h->publish_i64(h->userdata, name, s->kos_show[i]);
        name[4] = 'x';
        h->publish_i64(h->userdata, name, s->kos_x[i]);
    }
    for (i = 0; i < 8; i++) {
        name[0] = 'r'; name[1] = 'u'; name[2] = 'p'; name[3] = '_';
        name[4] = 'd'; name[5] = (char)('0' + i); name[6] = 0;
        h->publish_i64(h->userdata, name, s->rupee_d[i]);
        name[4] = 's';
        h->publish_i64(h->userdata, name, s->rupee_show[i]);
        name[4] = 'x';
        h->publish_i64(h->userdata, name, s->rupee_x[i]);
    }
}

static void sample(void *instance, const EdenDsmodHostApi *h) {
    Inst *in = instance ? (Inst *)instance : &g_inst;
    long long fallback = -1;
    if (!h) return;
    if (in->known_build && h->get_i64 && h->get_f64) {
        double ha = h->get_f64(h->userdata, "hp_a", -1.0);
        double hb = h->get_f64(h->userdata, "hp_b", -1.0);
        double hc = h->get_f64(h->userdata, "hp_c", -1.0);
        long long mag = h->get_i64(h->userdata, "magic", fallback);
        long long sp = h->get_i64(h->userdata, "special", fallback);
        long long ka = h->get_i64(h->userdata, "kos_a", fallback);
        long long kb = h->get_i64(h->userdata, "kos_b", fallback);
        long long kc = h->get_i64(h->userdata, "kos_c", fallback);
        long long ru = h->get_i64(h->userdata, "rupees", fallback);
        long long tm = h->get_i64(h->userdata, "timer", fallback);
        long long chime_on = h->get_i64(h->userdata, "chime_special_live", -1);
        if (chime_on != 0 && chime_on != 1)
            chime_on = h->get_i64(h->userdata, "@flag:chime_special", 1);
        match_sample(&in->match,
                     ha >= 0.0, (float)ha,
                     hb >= 0.0, (float)hb,
                     hc >= 0.0, (float)hc,
                     ok_i(mag, 0, 0xFFFF), (unsigned)(mag < 0 ? 0 : mag),
                     ok_i(sp, 0, 0xFFFF), (unsigned)(sp < 0 ? 0 : sp),
                     ok_i(ka, 0, HW_KO_MAX), (unsigned)(ka < 0 ? 0 : ka),
                     ok_i(kb, 0, HW_KO_MAX), (unsigned)(kb < 0 ? 0 : kb),
                     ok_i(kc, 0, HW_KO_MAX), (unsigned)(kc < 0 ? 0 : kc),
                     ok_i(ru, 0, HW_RUPEE_MAX), (unsigned)(ru < 0 ? 0 : ru),
                     ok_i(tm, 0, 216000), (unsigned)(tm < 0 ? 0 : tm),
                     chime_on ? 1 : 0,
                     KO_DIGIT_W, KO_DIGIT_GAP, KO_CENTER_X,
                     RUPEE_DIGIT_W, RUPEE_DIGIT_GAP, RUPEE_LEFT_X);
    }
    publish(h, &in->match);
}

static void tick(void *instance, const EdenDsmodHostApi *h) {
    (void)instance;
    (void)h;
}

static const EdenDsmodModuleApi API = {
    EDEN_DSMOD_MODULE_ABI_VERSION, sizeof(EdenDsmodModuleApi), 0, EDEN_DSMOD_MODULE_ABI_HASH,
    TITLE_ID, "Hyrule Warriors DE companion", 0,
    supports_build, create, destroy, sample, tick,
};

EXPORT const EdenDsmodModuleApi *eden_dsmod_get_module(uint32_t ver, uint64_t hash) {
    if (ver != EDEN_DSMOD_MODULE_ABI_VERSION || hash != EDEN_DSMOD_MODULE_ABI_HASH) return 0;
    return &API;
}
