"""records_check.py FILE.c NEAR: puts a check of tn_unbig into the C of `build --release --emit-c`, for records_fuzz.py; NEAR: how many of the
newest records are looked at before the table is used (16 in the runtime)."""
import sys,re
NEAR=None
CHK='''
static long rvm_n, rvm_tab, rvm_same;
#include <stdio.h>
static void rvm_end(void) __attribute__((destructor));
static void rvm_end(void) { if (getenv("RVM")) fprintf(stderr, "RVMSTAT %ld %ld\\n", rvm_n, rvm_tab); }
static int rvm_unbig0(tn_side *s, void *owner);
static void rvm_list(tn_side *s, tn_frees *f, const char *w) {
    if (f <= TN_FREES_ON || !f->on) return;
    int seen = f->seen == 0, low = f->low == 0; long gone = 0, n = 0;
    for (tn_bigrec *r = s->bigs; r; r = r->next) {
        if (r == f->seen) seen = 1;
        if (r == f->low) low = 1;
        if (seen && !low && r->owner && r->size >= 0) {
            const tn_text_at *t = f->owners.n ? &f->owners.at[tn_at_slot(&f->owners, r->owner)] : 0;
            if (!t || t->rec != r) { fprintf(stderr, "RVM: %s: a record is not in the table\\n", w); abort(); }
            n++;
        }
        if (seen && !low) gone += r->size == TN_GONE;
    }
    if (!seen || !low) { fprintf(stderr, "RVM: %s: seen/low not in the list\\n", w); abort(); }
    if (f->owners.n != n) { rvm_same++; if (getenv("RVMS")) { fprintf(stderr, "RVM: %s: %ld left over entries\\n", w, (long)f->owners.n - n); abort(); } }
}
static int tn_unbig(tn_side *s, void *owner) {
    tn_bigrec *w = 0; int dup = 0;
    for (tn_bigrec *r = s->bigs; r && tn_young_in(r, s); r = r->next) if (r->owner == owner && r->size >= 0) { if (!w) w = r; else dup++; }
    if (dup) { fprintf(stderr, "RVM: two records of one owner\\n"); abort(); }
    int is = rvm_unbig0(s, owner);
    rvm_n++;
    if (is != (w != 0)) { fprintf(stderr, "RVM: found %d, walk %d\\n", is, w != 0); abort(); }
    for (tn_bigrec *r = s->bigs; r; r = r->next) if (r->owner == owner && r->size >= 0) { fprintf(stderr, "RVM: record left\\n"); abort(); }
    if (w && w->size == TN_GONE) rvm_tab++;
    rvm_list(s, s->f, "f"); if (s->by) rvm_list(s, s->f1, "f1");
    return is;
}
'''
def patch(c,near):
    a='static int tn_unbig(tn_side *s, void *owner) {'
    assert c.count(a)==1, c.count(a)
    c=c.replace(a,'static int rvm_unbig0(tn_side *s, void *owner) {')
    b='// frees p, a value of shape d[i] (own::shape), with its parts'
    if b in c: c=c.replace(b,CHK+b,1)
    else:
        b='static void tn_objc_unrec(tn_side *s, void *o, const int32_t *d, int32_t i);'
        assert b in c; c=c.replace(b,CHK+b,1)
    assert '#define TN_REC_NEAR 16' in c
    return c.replace('#define TN_REC_NEAR 16','#define TN_REC_NEAR %d'%near)
if __name__=='__main__':
    p=sys.argv[1]; c=open(p).read(); open(p,'w').write(patch(c,int(sys.argv[2])))
