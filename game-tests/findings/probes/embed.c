// A host for the claims of spec/embedding.md. cc embed.c -I../../include libfledge.a -lm -lpthread -ldl
#include "fledge.h"
#include <stdio.h>
#include <string.h>
#include <pthread.h>
static int bad;
#define T(c) do { if (!(c)) { bad++; printf("BAD line %d: %s | %s\n", __LINE__, #c, err ? err : "-"); } if (err) { fledge_free_error(err); err = 0; } } while (0)
static fledge_program *g;
static fledge_value setting(void *u, const fledge_value *a, int32_t n) { (void)n; if (!strcmp(a[0].s, "colour")) return fledge_str(u); return fledge_error("no such setting"); }
static fledge_value again(void *u, const fledge_value *a, int32_t n) { (void)u; (void)n; char *e = 0; fledge_value r; fledge_value z = fledge_int(a[0].i); int c = fledge_call(g, "div", &z, 1, &r, &e); if (e) fledge_free_error(e); return fledge_int(c ? -c : r.i); }
static void *stop(void *p) { struct timespec t = {0, 100000000}; nanosleep(&t, 0); fledge_interrupt(p); return 0; }
int main(void) {
    char *err = 0; fledge_value r;
    T(!fledge_compile("fn f() -> int = \"a\"", &err) && err && strstr(err, "FDG0006"));
    T(fledge_host("fn setting(key: str) -> str", setting, "green") == 0); T(fledge_host("fn again(x: int) -> int", again, 0) == 0);
    fledge_program *p = g = fledge_compile(
        "fn shout(s: str, n: int) -> str {\n\tvar r = upper(s)\n\tfor i in 0..n { r += \"!\" }\n\treturn r\n}\n"
        "fn div(x: int) -> int = 10/x\nfn half(x: f64) -> f64 = x/2.0\nfn l(x: long) -> long = x+1\nfn no(b: bool) -> bool = !b\nfn none1() { }\n"
        "fn get(k: str) -> str = setting(k)\nfn nest(x: int) -> int = again(x)\nfn deep(n: int) -> int = n==0 ? 0 : 1+deep(n-1)\nfn quit() { exit(4) }\n"
        "fn mem(n: int) -> int {\n\tlet xs: [int] = []\n\tfor i in 0..n { push(xs, i) }\n\treturn len(xs)\n}\nfn spin() {\n\tvar i = 0\n\twhile true { i = (i+1)%7 }\n}\n"
        "fn loop(n: int) -> int {\n\tvar s = 0\n\tfor i in 0..n { s = (s+i)%1000 }\n\treturn s\n}\nfn lens(s: str) -> int = len(s)\nfn arr(x: [int]) -> int = len(x)\n", &err);
    T(p != 0); if (!p) return 1;
    fledge_value a[2] = {fledge_str("hi"), fledge_int(3)};
    T(fledge_call(p, "shout", a, 2, &r, &err) == 0 && r.kind == FLEDGE_STR && !strcmp(r.s, "HI!!!") && r.len == 5);
    T(fledge_call(p, "nope", a, 2, &r, &err) == 1 && err && strstr(err, "FDG0005"));
    T(fledge_call(p, "shout", a, 1, &r, &err) == 1 && err && strstr(err, "FDG0006"));
    T(fledge_call(p, "shout", a, -1, &r, &err) == 1 && err && strstr(err, "FDG0006")); T(fledge_call(p, "shout", 0, 2, &r, &err) == 1);
    a[0].len = -5; T(fledge_call(p, "lens", a, 1, &r, &err) == 1 && err && strstr(err, "FDG0006"));
    a[0].s = "a\0b"; a[0].len = 3; T(fledge_call(p, "lens", a, 1, &r, &err) == 0 && r.i == 3); a[0].len = -1; T(fledge_call(p, "lens", a, 1, &r, &err) == 0 && r.i == 1);
    a[0] = fledge_int(0); T(fledge_call(p, "div", a, 1, &r, &err) == 101 && err && strstr(err, "FDG1002")); a[0] = fledge_int(5); T(fledge_call(p, "div", a, 1, &r, &err) == 0 && r.i == 2);
    a[0] = fledge_int(5000000000LL); T(fledge_call(p, "div", a, 1, &r, &err) == 1); T(fledge_call(p, "l", a, 1, &r, &err) == 0 && r.i == 5000000001LL);
    a[0] = fledge_int(3); T(fledge_call(p, "half", a, 1, &r, &err) == 0 && r.kind == FLEDGE_FLOAT && r.f == 1.5);
    a[0] = fledge_bool(1); T(fledge_call(p, "no", a, 1, &r, &err) == 0 && r.kind == FLEDGE_BOOL && r.i == 0); T(fledge_call(p, "none1", 0, 0, &r, &err) == 0 && r.kind == FLEDGE_NONE);
    a[0] = fledge_str("colour"); T(fledge_call(p, "get", a, 1, &r, &err) == 0 && !strcmp(r.s, "green")); a[0] = fledge_str("x"); T(fledge_call(p, "get", a, 1, &r, &err) == 101 && err && strstr(err, "FDG1018") && strstr(err, "no such setting"));
    a[0] = fledge_int(0); T(fledge_call(p, "nest", a, 1, &r, &err) == 0 && r.i == -101); a[0] = fledge_int(2); T(fledge_call(p, "nest", a, 1, &r, &err) == 0 && r.i == 5);
    a[0] = fledge_int(100000000); T(fledge_call(p, "deep", a, 1, &r, &err) == 101 && err && strstr(err, "FDG1009")); a[0] = fledge_int(100); T(fledge_call(p, "deep", a, 1, &r, &err) == 0 && r.i == 100);
    T(fledge_call(p, "quit", 0, 0, &r, &err) == 101 && err && strstr(err, "FDG1016"));
    fledge_set_memory(p, 1 << 20); a[0] = fledge_int(5000000); T(fledge_call(p, "mem", a, 1, &r, &err) == 101 && err && strstr(err, "FDG1023")); a[0] = fledge_int(1000); T(fledge_call(p, "mem", a, 1, &r, &err) == 0 && r.i == 1000);
    int ok = 1; for (int i = 0; i < 300; i++) { ok &= fledge_call(p, "mem", a, 1, &r, &err) == 0; } T(ok); fledge_set_memory(p, 0);
    fledge_set_steps(p, 1000); a[0] = fledge_int(100000); T(fledge_call(p, "loop", a, 1, &r, &err) == 101 && err && strstr(err, "FDG1024")); a[0] = fledge_int(500); T(fledge_call(p, "loop", a, 1, &r, &err) == 0);
    unsigned long long s1 = fledge_steps(p); fledge_call(p, "loop", a, 1, &r, &err); T(s1 == fledge_steps(p) && s1 >= 500); printf("steps of loop(500): %llu\n", s1); fledge_set_steps(p, 0);
    fledge_set_time(p, 20000); T(fledge_call(p, "spin", 0, 0, &r, &err) == 101 && err && strstr(err, "FDG1025")); fledge_set_time(p, 0);
    fledge_set_interruptible(p, 1); pthread_t t; pthread_create(&t, 0, stop, p); T(fledge_call(p, "spin", 0, 0, &r, &err) == 101 && err && strstr(err, "FDG1026")); pthread_join(t, 0);
    T(fledge_call(p, "none1", 0, 0, &r, &err) == 0);
    fledge_context *cx = fledge_context_new(); T(!fledge_context_compile(cx, "fn f() -> str = read_file(\"/etc/hostname\")", &err) && err && strstr(err, "FDG0018"));
    T(fledge_allow(cx, "reed:./x", &err) == 1); T(fledge_allow(cx, "read:./data", &err) == 0);
    fledge_program *q = fledge_context_compile(cx, "allow read\nfn f(p: str) -> str = read_file(p)\nfn g() -> int = len(args())\n", &err); if (!q) printf("compile with allow line: %s\n", err); T(1);
    if (!q) q = fledge_context_compile(cx, "fn f(p: str) -> str = read_file(p)\n", &err); fledge_context_free(cx); T(q != 0);
    if (q) { a[0] = fledge_str("/etc/hostname"); T(fledge_call(q, "f", a, 1, &r, &err) == 101 && err && strstr(err, "FDG1027")); a[0] = fledge_str("data/../embed.c"); T(fledge_call(q, "f", a, 1, &r, &err) == 101 && err && strstr(err, "FDG1027")); a[0] = fledge_str("data/x"); T(fledge_call(q, "f", a, 1, &r, &err) == 0 && !strcmp(r.s, "in")); fledge_free(q); }
    T(!fledge_context_compile(fledge_context_new(), "fn f(k: str) -> str = setting(k)", &err));
    fledge_free(p); printf("%d bad\n", bad); return bad;
}
