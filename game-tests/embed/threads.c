/* Several threads of an engine use Fledge at once: calls of one shared program, calls back into the script, coroutines
 * that go on on another thread, programs that are compiled and freed next to running calls, reloads, interrupts.
 * threads JIT(0/1) SECONDS: every answer is checked; prints the number of rounds of each kind of work. */
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "fledge.h"
#define DIE(...) do { fprintf(stderr, "line %d: ", __LINE__); fprintf(stderr, __VA_ARGS__); fputc('\n', stderr); exit(1); } while (0)
static const char *src =
"fn add(a: int, b: int) -> int = a+b\n"
"fn words(n: int) -> str = join(map(range(0, n), i => $\"w{i}\"), \" \")\n"
"fn twice(n: int) -> int = host_add(n, n)+host_add(n, 1)\n"
"fn bad(n: int) -> int {\n\tlet xs = [1, 2, 3]\n\treturn xs[n]\n}\n"
"fn steps(n: int) -> int {\n\tvar s = 0\n\tlet xs = map(range(0, 50), i => str(i))\n\tfor i in 0..n {\n\t\twait(i)\n\t\ts += len(xs[i])+i\n\t}\n\treturn s\n}\n"
"fn spin() -> int {\n\tvar n = 0\n\twhile true { n = (n+1)%1000 }\n\treturn n\n}\n";
static fledge_context *cx;
static fledge_program *shared;
static atomic_int stop, spinning;
static atomic_long rounds[6];
static int jit;
static fledge_value h_add(void *u, const fledge_value *a, int32_t n) {
    (void)u; (void)n;
    fledge_value v; char *err = 0;
    if (fledge_call(shared, "add", a, 2, &v, &err)) DIE("nested: %s", err);
    return v;
}
static fledge_value h_wait(void *u, const fledge_value *a, int32_t n) { (void)u; (void)n; fledge_yield(a[0]); return fledge_none(); }
static fledge_program *compile(void) {
    char *err = 0;
    fledge_program *p = fledge_context_compile(cx, src, &err);
    if (!p) DIE("compile: %s", err);
    return p;
}
static void check(fledge_program *p, unsigned *r) {
    fledge_value a[2], v; char *err = 0;
    int x = rand_r(r)%1000;
    a[0] = fledge_int(x); a[1] = fledge_int(7);
    if (fledge_call(p, "add", a, 2, &v, &err) || v.i != x+7) DIE("add %d: %lld %s", x, (long long)v.i, err ? err : "");
    if (fledge_call(p, "twice", a, 1, &v, &err) || v.i != 3*x+1) DIE("twice %d: %lld %s", x, (long long)v.i, err ? err : "");
    a[0] = fledge_int(9);
    if (fledge_call(p, "bad", a, 1, &v, &err) != 101 || !err || !strstr(err, "FDG1001")) DIE("bad: %s", err ? err : "no error");
    fledge_free_error(err);
}
static void *calls(void *k) { unsigned r = (unsigned)(size_t)k; while (!stop) { check(shared, &r); rounds[0]++; } return 0; }
static void *programs(void *k) { unsigned r = (unsigned)(size_t)k; while (!stop) { fledge_program *p = compile(); check(p, &r); fledge_free(p); rounds[1]++; } return 0; }
/* a pool of coroutines: each resume is done by whichever of two threads takes it */
#define POOL 32
static struct { pthread_mutex_t m; fledge_co *co; int at; } pool[POOL];
static void *coroutines(void *k) {
    unsigned r = (unsigned)(size_t)k;
    while (!stop) {
        int i = rand_r(&r)%POOL;
        pthread_mutex_lock(&pool[i].m);
        fledge_value a = fledge_int(20), v; char *err = 0;
        if (!pool[i].co) { pool[i].co = fledge_co_new(shared, "steps", &a, 1, &err); pool[i].at = 0; if (!pool[i].co) DIE("co_new: %s", err); }
        int s = fledge_co_resume(pool[i].co, fledge_none(), &v, &err);
        if (s == 2) { if (v.i != pool[i].at++) DIE("yield %lld, not %d", (long long)v.i, pool[i].at-1); }
        else if (s) DIE("resume: %s", err);
        else { if (v.i != 220) DIE("steps: %lld", (long long)v.i); fledge_co_free(pool[i].co); pool[i].co = 0; rounds[2]++; }
        if (s == 2 && rand_r(&r)%50 == 0) { fledge_co_free(pool[i].co); pool[i].co = 0; rounds[3]++; }
        pthread_mutex_unlock(&pool[i].m);
    }
    return 0;
}
static void *spins(void *k) {
    fledge_program *p = k;
    while (!stop) {
        fledge_value v; char *err = 0;
        spinning = 1;
        if (fledge_call(p, "spin", 0, 0, &v, &err) != 101 || !err || !strstr(err, "FDG1026")) DIE("spin: %s", err ? err : "no error");
        fledge_free_error(err);
        rounds[4]++;
        struct timespec t = { 0, 3000000 }; nanosleep(&t, 0);
    }
    spinning = 2;
    return 0;
}
static void *watchdog(void *k) { while (spinning != 2) { struct timespec t = { 0, 1000000 }; nanosleep(&t, 0); if (spinning) fledge_interrupt(k); } return 0; }
int main(int argc, char **argv) {
    jit = argc > 1 && atoi(argv[1]);
    int secs = argc > 2 ? atoi(argv[2]) : 5;
    cx = fledge_context_new();
    fledge_context_host(cx, "fn host_add(a: int, b: int) -> int", h_add, 0);
    fledge_context_host(cx, "fn wait(n: int)", h_wait, 0);
    if (jit && fledge_context_jit(cx, 1)) DIE("no machine code here");
    shared = compile();
    fledge_program *sp = compile();
    fledge_set_interruptible(sp, 1);
    for (int i = 0; i < POOL; i++) pthread_mutex_init(&pool[i].m, 0);
    pthread_t t[7];
    pthread_create(&t[0], 0, calls, (void *)1); pthread_create(&t[1], 0, calls, (void *)2);
    pthread_create(&t[2], 0, programs, (void *)3);
    pthread_create(&t[3], 0, coroutines, (void *)4); pthread_create(&t[4], 0, coroutines, (void *)5);
    pthread_create(&t[5], 0, spins, sp); pthread_create(&t[6], 0, watchdog, sp);
    struct timespec w = { secs, 0 }; nanosleep(&w, 0);
    stop = 1;
    for (int i = 0; i < 7; i++) pthread_join(t[i], 0);
    for (int i = 0; i < POOL; i++) if (pool[i].co) fledge_co_free(pool[i].co);
    fledge_free(sp); fledge_free(shared); fledge_context_free(cx);
    printf("jit %d: %ld rounds of calls, %ld programs, %ld coroutines done, %ld dropped, %ld interrupts\n", jit, rounds[0], rounds[1], rounds[2], rounds[3], rounds[4]);
    return 0;
}
