#include "ph.h"
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <sys/resource.h>
static int bad, hits;
#define T(c) do { if (!(c)) { bad++; printf("BAD line %d: %s | %s\n", __LINE__, #c, ph_error() ? ph_error() : "-"); } } while (0)
static void on(void *c, const char *j) { hits++; (void)c; (void)j; }
static int32_t twice(void *c, int32_t x) { return x * *(int *)c; }
static int32_t back(void *c, int32_t x) { (void)c; return at(x); }
static int32_t backbad(void *c, int32_t x) { (void)c; at(99); return ph_error() ? 1000 + x : 0; }
static void *thr(void *a) { for (int i = 0; i < 2000; i++) { fl_str s = big(100 + i % 50); if (s.len != 100 + i % 50 || s.ptr[s.len]) bad++; int32_t v; if (coded(i % 20, &v) != (i % 20 > 10)) bad++; } ph_thread_end(); return a; }
static long rss(void) { struct rusage r; getrusage(RUSAGE_SELF, &r); return r.ru_maxrss; }
int main(void) {
    int32_t v = -7;
    T(ph_abi_version() == FLEDGE_PH_ABI_VERSION && FLEDGE_PH_ABI_VERSION == 1);
    Vec3 p[2] = {{0,0,0},{1,1,1}}, w[2] = {{1,2,3},{1,1,1}};
    step((fl_arr_Vec3){p,2}, (fl_arr_Vec3){w,2}, 0.5f); T(p[0].z == 1.5f && p[1].x == 1.5f && !ph_error());
    step((fl_arr_Vec3){p,2}, (fl_arr_Vec3){w,1}, 0.5f); T(ph_error() && strstr(ph_error(), "FDG1001")); T(p[0].x == 1.0f && p[1].x == 1.5f);
    T(!strcmp(ph_version().ptr, "1.0") && !ph_error());
    Mix m = mix((Mix){ .a = 200, .b = 1.5, .s = Shape_Ball, .c = 4 }); T(m.a == 200 && m.b == 3.0 && m.s == Shape_Box && m.c == 5);
    int32_t xs[3] = {1,2,3}; fl_arr_int g = grow((fl_arr_int){xs,3}); T(g.len == 4 && g.ptr[0] == 88 && g.ptr[3] == 5 && xs[0] == 77);
    fl_arr_str ws = words(fl_cstr("a bb c")); T(ws.len == 3 && !strcmp(ws.ptr[1].ptr, "bb") && ws.ptr[1].len == 2);
    ws = words((fl_str){"a bb c", 4}); T(ws.len == 2 && ws.ptr[1].len == 2);
    fl_str one = ws.ptr[1]; at(1); T(!strcmp(one.ptr, "bb"));          // valid during the next call
    T(find((fl_arr_int){xs,3}, 3, &v) == 0 && v == 2); T(find((fl_arr_int){xs,3}, 9, &v) == 1); T(find((fl_arr_int){xs,3}, 3, 0) == 0);
    T(opt(0) == -1 && opt(&(int32_t){6}) == 6);
    T(num(fl_cstr("big"), &v) == 1 && !strcmp(ph_error(), "too big") && ph_error_code() == -1);
    T(num(fl_cstr("12"), &v) == 0 && v == 12 && !ph_error());
    int st = num(fl_cstr("zz"), &v); printf("int(\"zz\"): %d %s\n", st, ph_error());
    T(coded(-1, &v) == 1 && ph_error_code() == 0); T(coded(20, &v) == 1 && ph_error_code() == 1); printf("text of Large(20): %s\n", ph_error());
    ph_on_error(on, 0); T(at(3) == 9 && hits == 0); T(at(5) == 0 && hits == 1 && strstr(ph_error(), "FDG1001"));
    int k = 5; T(apply((fl_fn_int__int){twice, &k}, 4) == 21); T(apply((fl_fn_int__int){back, 0}, 3) == 10);
    int r = apply((fl_fn_int__int){backbad, 0}, 3); T(r == 1004); printf("after a call whose callback failed inside: %s\n", ph_error() ? ph_error() : "NULL");
    fl_fn_int__int a = adder(10); ph_keep(); for (int i = 0; i < 100; i++) big(1000); T(a.fn(a.ctx, 1) == 11);
    quit(); T(ph_error() && strstr(ph_error(), "FDG1016"));
    at(1); T(!ph_error());
    pthread_t t[4]; for (int i = 0; i < 4; i++) pthread_create(&t[i], 0, thr, 0); for (int i = 0; i < 4; i++) pthread_join(t[i], 0);
    long before = rss(); for (int i = 0; i < 20000; i++) { big(10000); at(7); words(fl_cstr("a b c d")); } printf("growth in 20000 rounds: %ld KB\n", rss() - before);
    ph_thread_end(); T(at(2) == 4);
    printf("%d bad\n", bad); return bad;
}
