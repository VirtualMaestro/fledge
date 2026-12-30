// host.c SEED OBJECTS ROUNDS: objects of lib.fdg, each in a memory of its own, get random operations in a mixed order, on
// threads that change, with calls inside calls and errors. Each object must give what it gives alone in the usual memory.
#include "lib.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { fl_memory *m; fl_fn_int_int__long f; unsigned r, seed; int steps, loop; int64_t *want; int at; } Obj;
static int bad;
static __thread int depth;

static unsigned next(unsigned *r) { *r = *r * 1664525u + 1013904223u; return *r >> 8; }

static int64_t call(Obj *o, int what, int n) {
    fl_memory *before = o->m ? lib_memory_use(o->m) : NULL;
    int64_t x = o->f.fn(o->f.ctx, what, n);
    const char *e = lib_error();
    if (e && !strstr(e, "FDG1001")) { printf("error %s\n", e); __atomic_fetch_add(&bad, 1, __ATOMIC_RELAXED); }
    if (e) x = -7;
    if (o->m) lib_memory_use(before);
    else lib_keep(); // a later export would free it
    return x;
}
static int64_t ask(void *ctx, int32_t n, int64_t total);
static void open_in(Obj *o, unsigned seed, int own) {
    memset(o, 0, sizeof *o);
    o->seed = o->r = seed;
    o->loop = seed % 4 != 0;
    if (own) {
        o->m = lib_memory_new(seed % 3 == 0 ? 0 : seed % 30000);
        fl_memory *b = lib_memory_use(o->m);
        o->f = world_open((fl_fn_int_long__long){ ask, NULL }, o->loop);
        lib_memory_use(b);
    } else {
        o->f = world_open((fl_fn_int_long__long){ ask, NULL }, o->loop);
        lib_keep();
    }
}
// a call in the middle of an operation: another object that lives only here, and texts
static int64_t ask(void *ctx, int32_t n, int64_t total) {
    (void)ctx;
    if (depth > 2) return n;
    depth++;
    int64_t sum = total % 1000;
    if (n % 2) {
        fl_memory *b = NULL;
        int none = n % 5 == 0;
        if (none) b = lib_memory_use(NULL);
        Obj o;
        open_in(&o, (unsigned)n * 7919u, 1);
        for (int i = 0; i < 12; i++) { int w = next(&o.r) % 28; sum = sum * 31 % 1000003 + call(&o, w, next(&o.r) % 500) % 1000; }
        sum += call(&o, 100, 0) % 1000003;
        if (!lib_memory_free(o.m)) { printf("not freed\n"); bad++; }
        if (none) lib_memory_use(b);
    }
    fl_str t = world_text(n);
    sum += (int64_t)strlen(t.ptr) == t.len ? t.len : -1000000;
    depth--;
    return sum;
}
static int64_t some(Obj *o, int k) { // k operations, then all of the object in one number
    for (int i = 0; i < k; i++) {
        int what = next(&o->r) % 28, n = next(&o->r) % 1000;
        call(o, what, n);
        if (n % 40 == 0) { fl_str t = world_text(n); if (t.len < 6) bad++; }
    }
    return call(o, 100, 0);
}
typedef struct { Obj **o; int n; unsigned r; } Work;
static void *thread(void *p) {
    Work *w = p;
    for (int i = 0; i < w->n * 3; i++) {
        Obj *o = w->o[next(&w->r) % w->n];
        if (o->at == o->steps) continue;
        int64_t got = some(o, 25);
        if (got != o->want[o->at]) {
            printf("object %u step %d: %lld, alone %lld\n", o->seed, o->at, (long long)got, (long long)o->want[o->at]);
            __atomic_fetch_add(&bad, 1, __ATOMIC_RELAXED);
            o->at = o->steps;
            continue;
        }
        o->at++;
        if (next(&w->r) % 9 == 0) lib_thread_end();
    }
    lib_thread_end();
    return NULL;
}
static void fresh(Obj *o, unsigned seed, int steps) {
    Obj a;
    open_in(&a, seed, 0);
    int64_t *want = malloc(sizeof *want * steps);
    for (int i = 0; i < steps; i++) { want[i] = some(&a, 25); lib_keep(); }
    lib_thread_end();
    open_in(o, seed, 1);
    o->want = want, o->steps = steps;
}
int main(int argc, char **argv) {
    unsigned r = atoi(argv[1]);
    int n = argc > 2 ? atoi(argv[2]) : 12, rounds = argc > 3 ? atoi(argv[3]) : 20;
    Obj *all = calloc(n, sizeof *all), **p = malloc(sizeof *p * n);
    for (int i = 0; i < n; i++) fresh(p[i] = &all[i], next(&r) % 1000000, 5 + next(&r) % 20);
    for (int k = 0; k < rounds; k++) {
        for (int i = n - 1; i > 0; i--) { int j = next(&r) % (i + 1); Obj *t = p[i]; p[i] = p[j]; p[j] = t; }
        pthread_t t[4]; Work w[4];
        for (int i = 0; i < 4; i++) { w[i] = (Work){ p + n * i / 4, n * (i + 1) / 4 - n * i / 4, next(&r) }; pthread_create(&t[i], NULL, thread, &w[i]); }
        for (int i = 0; i < 4; i++) pthread_join(t[i], NULL);
        for (int i = 0; i < n; i++) if (all[i].at == all[i].steps || next(&r) % 20 == 0) {
            if (!lib_memory_free(all[i].m)) { printf("not freed\n"); bad++; }
            free(all[i].want);
            fresh(&all[i], next(&r) % 1000000, 5 + next(&r) % 20);
        }
    }
    for (int i = 0; i < n; i++) { lib_memory_free(all[i].m); free(all[i].want); }
    lib_thread_end();
    printf("%d bad\n", bad);
    return bad != 0;
}
