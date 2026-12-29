
#include <stdio.h>
#define NI __attribute__((no_instrument_function))
typedef struct { void *f; long long n, excl, incl; void *par; } kp_t;
static kp_t kp_tab[1<<16]; static struct { void *f; long long at, kids; } kp_st[4096]; static int kp_d; static int kp_on;
static tn_chunk *kp_c; static long long kp_base;
static NI long long kp_pos(void) {
    tn_chunk *c = tn_now_chunk; if (!c) return 0;
    if (c != kp_c) { kp_c = c; kp_base = 0; for (tn_chunk *b = c->before; b; b = b->before) kp_base += b->end - (char *)b; }
    return kp_base + (tn_cur - (char *)c);
}
static NI kp_t *kp_find(void *f, void *par) { size_t h = (((size_t)f >> 3) * 31 + ((size_t)par >> 3)) & 0xffff; while (kp_tab[h].f && (kp_tab[h].f != f || kp_tab[h].par != par)) h = (h + 1) & 0xffff; kp_tab[h].f = f; kp_tab[h].par = par; return kp_tab + h; }
NI void __cyg_profile_func_enter(void *f, void *c) { if (kp_d < 4096) { kp_st[kp_d].f = f; kp_st[kp_d].at = kp_pos(); kp_st[kp_d].kids = 0; } kp_d++; }
NI void __cyg_profile_func_exit(void *f, void *c) {
    kp_d--; if (kp_d >= 4096 || kp_d < 0) return;
    long long k = kp_pos() - kp_st[kp_d].at; kp_t *t = kp_find(f, kp_d ? kp_st[kp_d-1].f : 0); t->n++; t->incl += k; t->excl += k - kp_st[kp_d].kids;
    if (kp_d) kp_st[kp_d-1].kids += k;
}
__attribute__((destructor)) static NI void kp_out(void) { FILE *o = fopen("kept.txt", "w"); for (int i = 0; i < 1<<16; i++) if (kp_tab[i].f) fprintf(o, "%lx %lx %lld %lld %lld\n", (long)kp_tab[i].f, (long)kp_tab[i].par, kp_tab[i].n, kp_tab[i].excl, kp_tab[i].incl); fclose(o); }
