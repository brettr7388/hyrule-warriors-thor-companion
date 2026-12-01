/* Hyrule Warriors DE dual-screen module: scales declarative reads, holds the
 * last good sample, resets on a new match, and edge-triggers the special-full
 * pulse. Also publishes a short status line (hw_status / hw_diag) so a page that
 * never leaves "waiting" says why. Freestanding C. Read-only: never writes
 * guest memory. */
#include "dsmod_module_abi.h"
#include "match.h"

#define TITLE_ID UINT64_C(0x0100AE00096EA000)
#define BUILD_V101 "815A2C19D1767896" /* title v1 = update 1.0.1: mapped */
#define BUILD_V100 "0C869F41B8B9175E" /* title v0 = base 1.0.0: no public map */
#define EXPORT   __attribute__((visibility("default")))

/* Must match the canvas layout in gen_assets.py / the preview renderer. */
#define KO_DIGIT_W 118
#define KO_DIGIT_GAP -8
#define KO_CENTER_X 620
#define RUPEE_DIGIT_W 48
#define RUPEE_DIGIT_GAP 0
#define RUPEE_LEFT_X 210

/* hw_status values (the page picks its banner from these). */
#define HW_STATUS_V101 1      /* mapped build: battle page / WAITING FOR GAME */
#define HW_STATUS_V100 2      /* base game: UPDATE GAME TO 1.0.1 */
#define HW_STATUS_NO_DATA 3   /* mapped build but Eden found no data file */

/* Fallbacks no real read can produce, so "not published" is told apart from 0. */
#define MISSING_I64 (-987654321LL)
#define MISSING_F64 (-987654321.0)

typedef struct Inst {
    MatchState match;
    int build_kind;  /* HW_STATUS_* or 0 when unknown */
    int data_match;  /* host found <BID>.json for this build */
    char diag[160];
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

static int classify(const char *hex) {
    if (!hex) return 0;
    {
        int i;
        for (i = 0; i < 16; i++)
            if (!hex[i]) return 0;
    }
    if (prefix16(hex, BUILD_V101)) return HW_STATUS_V101;
    if (prefix16(hex, BUILD_V100)) return HW_STATUS_V100;
    return 0;
}

static EdenDsmodBool supports_build(const char *build_hex) {
    return classify(build_hex) ? EDEN_DSMOD_TRUE : EDEN_DSMOD_FALSE;
}

/* ---- tiny freestanding text builder for hw_diag ---- */
typedef struct Text { char *p; unsigned n, cap; } Text;

static void t_str(Text *t, const char *s) {
    while (s && *s && t->n + 1 < t->cap) t->p[t->n++] = *s++;
    t->p[t->n] = 0;
}

static int contains(const char *hay, const char *needle) {
    const char *h, *a, *b;
    if (!hay || !needle) return 0;
    for (h = hay; *h; h++) {
        for (a = h, b = needle; *a && *b && *a == *b; a++, b++) {}
        if (!*b) return 1;
    }
    return 0;
}

static void *create(const EdenDsmodHostApi *h, const char *config_json) {
    Inst *in = &g_inst;
    unsigned char *p = (unsigned char *)in;
    unsigned n;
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
        in->build_kind = classify(hex);
    }
    /* Eden adds "_build_match" to the config: true when it loaded <BID>.json. */
    in->data_match = contains(config_json, "\"_build_match\":true") ||
                     contains(config_json, "\"_build_match\": true");
    if (in->build_kind == HW_STATUS_V101 && !in->data_match && config_json &&
        !contains(config_json, "_build_match"))
        in->data_match = 1; /* older host without the key: assume the file loaded */
    if (h && h->log)
        h->log(h->userdata, EDEN_DSMOD_LOG_INFO,
               in->build_kind == HW_STATUS_V101 ? "hwde: 1.0.1, match module ready"
               : in->build_kind == HW_STATUS_V100 ? "hwde: base game 1.0.0, update to 1.0.1"
                                                  : "hwde: unknown build");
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

/* One field of the status line: "HP ok", "HP no" (no read), "HP bad" (out of range). */
static void diag_field(Text *t, const char *label, int got, int ok) {
    t_str(t, "  ");
    t_str(t, label);
    t_str(t, got ? (ok ? " ok" : " bad") : " no");
}

static int hp_ok(double v) { return v == v && v >= 0.0 && v <= (double)HW_HP_ABS_MAX; }

static void sample(void *instance, const EdenDsmodHostApi *h) {
    Inst *in = instance ? (Inst *)instance : &g_inst;
    Text t;
    int status;
    if (!h) return;
    t.p = in->diag;
    t.n = 0;
    t.cap = sizeof in->diag;
    in->diag[0] = 0;
    status = in->build_kind;
    if (status == HW_STATUS_V101 && !in->data_match) status = HW_STATUS_NO_DATA;

    if (status == HW_STATUS_V101 && h->get_i64 && h->get_f64) {
        double ha = h->get_f64(h->userdata, "hp_a", MISSING_F64);
        double hb = h->get_f64(h->userdata, "hp_b", MISSING_F64);
        double hc = h->get_f64(h->userdata, "hp_c", MISSING_F64);
        long long mag = h->get_i64(h->userdata, "magic", MISSING_I64);
        long long sp = h->get_i64(h->userdata, "special", MISSING_I64);
        long long ka = h->get_i64(h->userdata, "kos_a", MISSING_I64);
        long long kb = h->get_i64(h->userdata, "kos_b", MISSING_I64);
        long long kc = h->get_i64(h->userdata, "kos_c", MISSING_I64);
        long long ru = h->get_i64(h->userdata, "rupees", MISSING_I64);
        long long tm = h->get_i64(h->userdata, "timer", MISSING_I64);
        int ga = ha != MISSING_F64, gb = hb != MISSING_F64, gc = hc != MISSING_F64;
        int oa = ga && hp_ok(ha), ob = gb && hp_ok(hb), oc = gc && hp_ok(hc);
        int gm = mag != MISSING_I64, gs = sp != MISSING_I64;
        int gka = ka != MISSING_I64, gkb = kb != MISSING_I64, gkc = kc != MISSING_I64;
        int gr = ru != MISSING_I64, gt = tm != MISSING_I64;
        int om = gm && ok_i(mag, 0, 0xFFFF), os = gs && ok_i(sp, 0, 0xFFFF);
        int oka = gka && ok_i(ka, 0, HW_KO_MAX), okb = gkb && ok_i(kb, 0, HW_KO_MAX);
        int okc = gkc && ok_i(kc, 0, HW_KO_MAX);
        int orr = gr && ok_i(ru, 0, HW_RUPEE_MAX), ot = gt && ok_i(tm, 0, 216000);
        match_sample(&in->match,
                     oa, (float)(oa ? ha : 0.0),
                     ob, (float)(ob ? hb : 0.0),
                     oc, (float)(oc ? hc : 0.0),
                     om, (unsigned)(om ? mag : 0),
                     os, (unsigned)(os ? sp : 0),
                     oka, (unsigned)(oka ? ka : 0),
                     okb, (unsigned)(okb ? kb : 0),
                     okc, (unsigned)(okc ? kc : 0),
                     orr, (unsigned)(orr ? ru : 0),
                     ot, (unsigned)(ot ? tm : 0),
                     1, /* special-full pulse is always on */
                     KO_DIGIT_W, KO_DIGIT_GAP, KO_CENTER_X,
                     RUPEE_DIGIT_W, RUPEE_DIGIT_GAP, RUPEE_LEFT_X);
        /* Shown only while not in a battle, so a page stuck on WAITING says which
         * reads fail ("no" = chain did not resolve, "bad" = resolved, out of range). */
        t_str(&t, "GAME 1.0.1");
        diag_field(&t, "HP", ga || gb || gc, oa || ob || oc);
        diag_field(&t, "MAG", gm, om);
        diag_field(&t, "SP", gs, os);
        diag_field(&t, "KO", gka || gkb || gkc, oka || okb || okc);
        diag_field(&t, "RUP", gr, orr);
        diag_field(&t, "CLK", gt, ot);
    } else {
        /* Not mapped: never leave "waiting" on stale values. */
        in->match.in_match = 0;
        if (status == HW_STATUS_V100) {
            t_str(&t, "GAME 1.0.0 (" BUILD_V100 ")  NEEDS UPDATE 1.0.1");
        } else if (status == HW_STATUS_NO_DATA) {
            t_str(&t, "GAME 1.0.1  DATA FILE NOT LOADED, REINSTALL THE ZIP");
        } else {
            t_str(&t, "UNKNOWN GAME BUILD");
        }
    }
    publish(h, &in->match);
    if (h->publish_i64) {
        h->publish_i64(h->userdata, "hw_status", status);
    }
    if (h->publish_text) h->publish_text(h->userdata, "hw_diag", in->diag);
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
