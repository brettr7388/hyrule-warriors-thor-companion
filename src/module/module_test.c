/* Host-side test of the native module against a fake Eden host: build gating,
 * the status / diagnostic keys, and a live sample leaving "waiting". */
#include <stdio.h>
#include <string.h>
#include "0100AE00096EA000.c"

static int fails;
#define EXPECT(c, m) do { if (!(c)) { fprintf(stderr, "FAIL: %s\n", m); fails++; } } while (0)

typedef struct { const char *k; double v; } KV;
static KV vals[32]; static int nvals;
static char texts[4][2][200]; static int ntexts;
static long long pub_i[64]; static const char *pub_k[64]; static int npub;

static void reset_pub(void) { npub = 0; ntexts = 0; }
static void set(const char *k, double v) { vals[nvals].k = k; vals[nvals].v = v; nvals++; }
static int find(const char *k, double *out) {
    int i; for (i = 0; i < nvals; i++) if (!strcmp(vals[i].k, k)) { *out = vals[i].v; return 1; }
    return 0;
}
static int64_t get_i64(void *u, const char *k, int64_t fb) { double v; (void)u; return find(k, &v) ? (int64_t)v : fb; }
static double get_f64(void *u, const char *k, double fb) { double v; (void)u; return find(k, &v) ? v : fb; }
static void pi64(void *u, const char *k, int64_t v) { (void)u; if (npub < 64) { pub_k[npub] = k; pub_i[npub] = v; npub++; } }
static void pf64(void *u, const char *k, double v) { (void)u; (void)k; (void)v; }
static void ptext(void *u, const char *k, const char *v) {
    (void)u; if (ntexts < 4) { snprintf(texts[ntexts][0], 200, "%s", k); snprintf(texts[ntexts][1], 200, "%s", v); ntexts++; }
}
static long long last_i(const char *k) {
    int i; long long r = -999; for (i = 0; i < npub; i++) if (!strcmp(pub_k[i], k)) r = pub_i[i];
    return r;
}
static const char *last_text(const char *k) {
    int i; for (i = ntexts - 1; i >= 0; i--) if (!strcmp(texts[i][0], k)) return texts[i][1];
    return "";
}

static EdenDsmodHostApi host_for(const char *hex) {
    EdenDsmodHostApi h; int i;
    memset(&h, 0, sizeof h);
    for (i = 0; i < 8; i++) {
        unsigned v; sscanf(hex + 2 * i, "%2x", &v); h.build_id[i] = (uint8_t)v;
    }
    h.get_i64 = get_i64; h.get_f64 = get_f64; h.publish_i64 = pi64; h.publish_f64 = pf64;
    h.publish_text = ptext;
    return h;
}

int main(void) {
    const EdenDsmodModuleApi *api = eden_dsmod_get_module(EDEN_DSMOD_MODULE_ABI_VERSION, EDEN_DSMOD_MODULE_ABI_HASH);
    EXPECT(api != 0, "entry point returns the API");
    EXPECT(api->supports_build("815A2C19D176789688FF33EA875C26C5") == EDEN_DSMOD_TRUE, "1.0.1 supported");
    EXPECT(api->supports_build("0c869f41b8b9175e29b2329f594e0a4f") == EDEN_DSMOD_TRUE, "1.0.0 accepted (to explain itself)");
    EXPECT(api->supports_build("0123456789ABCDEF") == EDEN_DSMOD_FALSE, "unknown build rejected");
    EXPECT(api->supports_build("815A") == EDEN_DSMOD_FALSE, "short id rejected");
    EXPECT(api->supports_build(0) == EDEN_DSMOD_FALSE, "null rejected");

    /* Base game: status 2, never in match, diagnostic says update. */
    {
        EdenDsmodHostApi h = host_for("0C869F41B8B9175E");
        void *inst = api->create(&h, "{\"_build_match\":false}");
        nvals = 0; set("kos_c", 12); reset_pub();
        api->sample(inst, &h);
        EXPECT(last_i("hw_status") == 2, "1.0.0 -> hw_status 2");
        EXPECT(last_i("in_match") == 0, "1.0.0 -> not in match");
        EXPECT(strstr(last_text("hw_diag"), "NEEDS UPDATE 1.0.1") != 0, "1.0.0 diag text");
    }
    /* 1.0.1, nothing readable yet (menus): waiting, diag shows dashes. */
    {
        EdenDsmodHostApi h = host_for("815A2C19D1767896");
        void *inst = api->create(&h, "{\"_build_id\":\"815A\",\"_build_match\":true}");
        nvals = 0; reset_pub();
        api->sample(inst, &h);
        EXPECT(last_i("hw_status") == 1, "1.0.1 -> hw_status 1");
        EXPECT(last_i("in_match") == 0, "no reads -> waiting");
        EXPECT(strstr(last_text("hw_diag"), "HP no") != 0, "diag marks missing HP");
        printf("diag (menus): %s\n", last_text("hw_diag"));
        /* In battle: HP + KOs + special readable. */
        set("hp_a", 3600); set("hp_b", 4800); set("hp_c", 3600);
        set("special", 0x0203); set("magic", 0x0101); set("kos_c", 12); set("rupees", 1860);
        reset_pub();
        api->sample(inst, &h);
        EXPECT(last_i("in_match") == 1, "live reads -> in match");
        EXPECT(last_i("hp_halves") == 15, "7.5 hearts");
        EXPECT(last_i("kos") == 12, "12 KOs");
        EXPECT(last_i("special_stocks") == 2, "2 special stocks");
        EXPECT(strstr(last_text("hw_diag"), "KO ok") != 0, "diag marks KOs ok");
        printf("diag (battle): %s\n", last_text("hw_diag"));
        /* Garbage HP float is reported as out of range, not as missing. */
        nvals = 0; set("hp_a", -5.0); reset_pub();
        api->sample(inst, &h);
        EXPECT(strstr(last_text("hw_diag"), "HP bad") != 0, "diag marks out-of-range HP");
        /* Special full: the pulse fires with no settings flag published at all. */
        nvals = 0; set("hp_a", 4800); set("special", 0x0303); reset_pub();
        api->sample(inst, &h);
        EXPECT(last_i("chime") == 1, "special-full pulse always on");
    }
    /* 1.0.1 but Eden did not load the data file. */
    {
        EdenDsmodHostApi h = host_for("815A2C19D1767896");
        void *inst = api->create(&h, "{\"_build_match\":false}");
        nvals = 0; reset_pub();
        api->sample(inst, &h);
        EXPECT(last_i("hw_status") == 3, "1.0.1 without data file -> hw_status 3");
    }
    if (fails) { fprintf(stderr, "%d failure(s)\n", fails); return 1; }
    printf("module_test: all passed\n");
    return 0;
}
