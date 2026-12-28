/* An engine that calls its scripts for a long time (spec/embedding.md): memory must stay flat, and each way to run them must
 * give the same. Usage: long SCRIPT MODE CASE CALLS, MODE 0 interpreter, 1 machine code. Prints a digest and, on stderr, the
 * memory in KB after the first tenth of the calls and at the end. Build: cc -O2 -I include long.c libfledge.a -lm -lpthread -ldl */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "fledge.h"

typedef struct { float x, z; int32_t hp; uint8_t team; bool alive; } Unit;
static Unit units[64];
static fledge_program *prog;
static fledge_context *cx;
static uint64_t digest = 14695981039346656037u;
static long alive;
static void mix(const void *p, size_t n) { for (const unsigned char *s = p; n--; s++) digest = (digest ^ *s) * 1099511628211u; }
static void mixi(int64_t i) { mix(&i, 8); }
static long rss(void) {
    long pages = 0, all = 0;
    FILE *f = fopen("/proc/self/statm", "r");
    if (f) { if (fscanf(f, "%ld %ld", &all, &pages) != 2) pages = 0; fclose(f); }
    return pages * (sysconf(_SC_PAGESIZE) / 1024);
}
static fledge_value h_unit(void *u, const fledge_value *a, int32_t n) { return fledge_struct(&units[a[0].i]); }
static fledge_value h_say(void *u, const fledge_value *a, int32_t n) { mix(a[0].s, (size_t)a[0].len); return fledge_none(); }
static fledge_value h_no(void *u, const fledge_value *a, int32_t n) { return fledge_error("the host says no"); }
static fledge_value h_again(void *u, const fledge_value *a, int32_t n) {
    char name[32]; snprintf(name, sizeof name, "%.*s", (int)a[0].len, a[0].s);
    fledge_value r, arg = fledge_int(a[1].i); char *err = 0;
    if (fledge_call(prog, name, &arg, 1, &r, &err)) { fledge_free_error(err); return fledge_error("inner"); }
    return fledge_int(r.i);
}
static void tex_end(void *p) { alive--; free(p); }
static fledge_value h_load(void *u, const fledge_value *a, int32_t n) { int *t = malloc(4); *t = (int)a[0].len; alive++; return fledge_handle_temp("Texture", t); }
static fledge_value h_size(void *u, const fledge_value *a, int32_t n) { int *t = fledge_handle_get(a[0], "Texture"); return t ? fledge_int(*t) : fledge_error("not a texture"); }
static fledge_value h_pause(void *u, const fledge_value *a, int32_t n) { return fledge_yield(a[0]); }

static char *slurp(const char *path) {
    FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(2); }
    char *s = calloc(1, 1 << 16); if (!fread(s, 1, (1 << 16) - 1, f)) exit(2); fclose(f); return s;
}
static void die(const char *what, char *err) { printf("%s: %s\n", what, err ? err : "?"); exit(3); }
static void setup(int jit) {
    cx = fledge_context_new();
    if (fledge_type(cx, "struct Unit { x: f32, z: f32, hp: int, team: u8, alive: bool }") != sizeof(Unit)) die("size", 0);
    if (fledge_handle_type(cx, "Texture", tex_end)) die("handle", 0);
    fledge_context_host(cx, "fn unit(id: int) -> Unit", h_unit, 0); fledge_context_host(cx, "fn say(s: str)", h_say, 0);
    fledge_context_host(cx, "fn no(s: str)", h_no, 0); fledge_context_host(cx, "fn again(name: str, t: int) -> int", h_again, 0);
    fledge_context_host(cx, "fn load(name: str) -> Texture", h_load, 0); fledge_context_host(cx, "fn size(t: Texture) -> int", h_size, 0);
    fledge_context_host(cx, "fn pause(i: int) -> int", h_pause, 0);
    if (fledge_context_jit(cx, jit)) die("jit", 0);
}
static void code(int r, char *err) {
    const char *p = err ? strstr(err, "\"code\":\"") : 0;
    mixi(r); if (p) mix(p + 8, 7);
    fledge_free_error(err);
}
static fledge_value call(const char *f, fledge_value *a, int n, int want) {
    fledge_value r = fledge_none(); char *err = 0;
    int c = fledge_call(prog, f, a, n, &r, &err);
    if (c != want) die(f, err);
    if (c) { code(c, err); r = fledge_none(); }
    return r;
}

int main(int argc, char **argv) {
    if (argc < 5) return 2;
    char *src = slurp(argv[1]), *err = 0; int jit = atoi(argv[2]); const char *w = argv[3]; long n = atol(argv[4]), early = 0;
    for (int i = 0; i < 64; i++) units[i] = (Unit){(float)i, (float)-i, 40 + i, (uint8_t)(i % 3), i % 2};
    setup(jit);
    if (!(prog = fledge_context_compile(cx, src, &err))) die("compile", err);
    #define IS(x) (!strcmp(w, x))
    if (IS("time")) fledge_set_time(prog, 300);
    if (IS("steps")) fledge_set_steps(prog, 3000);
    if (IS("memory")) fledge_set_memory(prog, 1 << 20);
    for (long t = 0; t < n; t++) {
        int k = (int)(t % 1000000); fledge_value a[2] = {fledge_int(k), fledge_int(k)}, r;
        if (IS("numbers")) mixi(call("numbers", a, 1, 0).i);
        else if (IS("texts")) { a[0] = fledge_str("orc"); r = call("texts", a, 2, 0); mix(r.s, (size_t)r.len); }
        else if (IS("owned")) { a[0] = fledge_str("orc"); if (fledge_call_owned(prog, "texts", a, 2, &r, &err)) die(w, err); mix(r.s, (size_t)r.len); fledge_free_string(r.s, r.len); }
        else if (IS("struct")) { a[0] = fledge_struct(&units[k % 64]); call("move", a, 2, 0); }
        else if (IS("array")) { a[0] = fledge_array(units, 64); mixi(call("think", a, 2, 0).i); if (t % 40 == 0) for (int i = 0; i < 64; i++) units[i].hp = 40 + i; }
        else if (IS("push")) { int32_t xs[8] = {1, 2, 3, 4, 5, 6, 7, 8}; a[0] = fledge_array(xs, 8); mixi(call("grow", a, 2, 0).i); mix(xs, sizeof xs); }
        else if (IS("back")) mixi(call("back", a, 1, 0).i);
        else if (IS("error")) call("wrong", a, 1, 101);
        else if (IS("refused")) call("refused", a, 1, 101);
        else if (IS("made")) { r = call("made", a, 1, 0); mix(r.s, (size_t)r.len * 4); }
        else if (IS("made_unit")) { r = call("made_unit", a, 1, 0); mix(&((const Unit *)r.s)->hp, 4); }
        else if (IS("handle")) mixi(call("texture", a, 1, 0).i);
        else if (IS("coroutine") || IS("dropped")) {
            fledge_co *co = fledge_co_new(prog, "patrol", a, 1, &err); if (!co) die(w, err);
            fledge_value in = fledge_none(); int c, i = 0, most = IS("dropped") ? k % 4 : 9;
            while (i < most && (c = fledge_co_resume(co, in, &r, &err)) == 2) { mixi(r.i); in = fledge_int(r.i + k); i++; }
            if (most == 9) { if (c) die(w, err); mixi(r.i); }
            fledge_co_free(co);
        }
        else if (IS("time") || IS("steps")) call("spin", a, 1, 101);
        else if (IS("memory")) call("hold", a, 1, 101);
        else if (IS("reload")) {
            char *s2 = malloc(strlen(src) + 64); sprintf(s2, "%s\nfn extra%d(t: int) -> int = t+%d\n", src, k % 3, k % 100);
            if (fledge_reload(prog, s2, &err)) die(w, err);
            free(s2); mixi(call("numbers", a, 1, 0).i);
            char nm[16]; sprintf(nm, "extra%d", k % 3); mixi(call(nm, a, 1, 0).i);
        }
        else if (IS("badreload")) { char *e = 0; if (!fledge_reload(prog, "fn numbers(t: int) -> int = t+\"x\"", &e)) die("took a bad reload", 0); fledge_free_error(e); mixi(call("numbers", a, 1, 0).i); }
        else if (IS("compile")) { fledge_program *p = fledge_context_compile(cx, src, &err); if (!p) die(w, err); if (fledge_call(p, "numbers", a, 1, &r, &err)) die(w, err); mixi(r.i); fledge_free(p); }
        else if (IS("context")) { fledge_free(prog); fledge_context_free(cx); setup(jit); if (!(prog = fledge_context_compile(cx, src, &err))) die(w, err); mixi(call("numbers", a, 1, 0).i); }
        else die("no such case", 0);
        if (t == n / 10) early = rss();
    }
    mix(units, sizeof units);
    long end = rss();
    printf("%s %016llx handles %ld\n", w, (unsigned long long)digest, alive);
    fprintf(stderr, "%ld %ld\n", early, end);
    fledge_free(prog); fledge_context_free(cx); free(src);
    return 0;
}
