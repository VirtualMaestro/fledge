/* host LIB program for reload_fuzz.py: host DIR: DIR/v0.fdg .. vN.fdg are versions of one program; its loops call
 * swap(), which reloads the next version. Prints what the program notes, and after each reload the answer.
 * host DIR model: DIR/model.fdg has all versions; swap() takes the versions that were accepted (DIR/took). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "fledge.h"
static fledge_program *prog; static char *dir; static int now, next = 1, model, every, took[4096], ntook, calls;
static char *text(const char *name) {
    char p[4096]; snprintf(p, sizeof p, "%s/%s", dir, name);
    FILE *f = fopen(p, "rb"); if (!f) return NULL;
    char *s = calloc(1, 4 << 20); if (!fread(s, 1, (4 << 20) - 1, f)) s[0] = 0;
    fclose(f); return s;
}
static fledge_value swap(void *u, const fledge_value *a, int32_t n) {
    (void)u; (void)a; (void)n;
    if (++calls % every) return fledge_int(0);
    if (model) { if (next <= ntook) now = took[next - 1]; next++; return fledge_int(0); }
    char name[64]; snprintf(name, sizeof name, "v%d.fdg", next);
    char *s = text(name), *e = NULL;
    if (s) {
        int r = fledge_reload(prog, s, &e);
        if (!r) now = next;
        took[ntook++] = now; next++;
        fprintf(stderr, "reload %d %s\n", r, e ? e : "");
        fledge_free_error(e); free(s);
    }
    return fledge_int(0);
}
static fledge_value ver(void *u, const fledge_value *a, int32_t n) { (void)u; (void)a; (void)n; return fledge_int(now); }
static fledge_value note(void *u, const fledge_value *a, int32_t n) { (void)u; (void)n; printf("%lld\n", (long long)a[0].i); return fledge_int(0); }
int main(int c, char **v) {
    dir = v[1]; every = atoi(v[2]); model = c > 3;
    fledge_host("fn swap() -> int", swap, 0); fledge_host("fn ver() -> int", ver, 0); fledge_host("fn note(x: int) -> int", note, 0);
    char p[4096], *e = NULL; snprintf(p, sizeof p, "%s/took", dir);
    if (model) { FILE *f = fopen(p, "r"); while (fscanf(f, "%d", &took[ntook]) == 1) ntook++; fclose(f); }
    prog = fledge_compile(text(model ? "model.fdg" : "v0.fdg"), &e);
    if (!prog) { fprintf(stderr, "compile %s\n", e); return 3; }
    for (int k = 0;; k++) {
        char name[32]; snprintf(name, sizeof name, "run%d", k); fledge_value r;
        int x = fledge_call(prog, name, NULL, 0, &r, &e);
        if (x == 1) break;
        if (x) { printf("error %.60s\n", e); fledge_free_error(e); } else printf("run%d %lld\n", k, (long long)r.i);
    }
    fledge_free(prog);
    if (!model) { FILE *f = fopen(p, "w"); for (int i = 0; i < ntook; i++) fprintf(f, "%d\n", took[i]); fclose(f); }
    return 0;
}
