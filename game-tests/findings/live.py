#!/usr/bin/env python3
"""Which lines of a Fledge program made the memory that is still held at its end.
Usage: python3 live.py FLEDGE FILE.fdg ROUNDS [DEPTH]    (Linux, clang; builds with -g and --emit-c)
Each word of an arena remembers the call stack that took it last; at the exit the words are summed by the .fdg lines."""
import os,re,subprocess,sys,tempfile,collections
F,file,n=sys.argv[1:4]; depth=int(sys.argv[4]) if len(sys.argv)>4 else 2
HOOK=r'''#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define LV_D 10
typedef struct { void *pc[LV_D]; int64_t live, all, n; } lv_site;
static lv_site lv_s[65536]; static int lv_ns = 1;
typedef struct { uintptr_t page; uint16_t w[512]; } lv_page;
static lv_page **lv_t; static size_t lv_cap = 1 << 22;
static uint16_t lv_find(void **pc) {
    uint64_t h = 1469598103934665603u; for (int i = 0; i < LV_D; i++) h = (h ^ (uintptr_t)pc[i]) * 1099511628211u;
    static uint16_t idx[1 << 18]; size_t i = (h ^ h >> 29) & ((1 << 18) - 1);
    while (idx[i]) { if (!memcmp(lv_s[idx[i]].pc, pc, sizeof lv_s[0].pc)) return idx[i]; i = (i + 1) & ((1 << 18) - 1); }
    if (lv_ns > 65000) return 0;
    memcpy(lv_s[lv_ns].pc, pc, sizeof lv_s[0].pc); return idx[i] = (uint16_t)lv_ns++;
}
__attribute__((noinline)) static void lv_note(void *p, int64_t n) {
    void *pc[LV_D] = {0}; void **fp = __builtin_frame_address(0);
    extern void *__libc_stack_end;
    for (int i = 0; i < LV_D && fp && (void *)fp < __libc_stack_end; i++) { pc[i] = fp[1]; void **up = fp[0]; if (up <= fp) break; fp = up; }
    uint16_t s = lv_find(pc); lv_s[s].all += n; lv_s[s].n++;
    if (!lv_t) lv_t = calloc(lv_cap, sizeof *lv_t);
    for (uintptr_t a = (uintptr_t)p, e = a + (uintptr_t)n; a < e; a += 8) {
        static lv_page *last; uintptr_t g = a >> 12;
        if (!last || last->page != g) { size_t i = (g * 11400714819323198485u) >> 42; while (lv_t[i] && lv_t[i]->page != g) i = (i + 1) & (lv_cap - 1); if (!lv_t[i]) { lv_t[i] = calloc(1, sizeof(lv_page)); lv_t[i]->page = g; } last = lv_t[i]; }
        last->w[(a >> 3) & 511] = s;
    }
}
__attribute__((destructor)) static void lv_end(void) {
    if (lv_t) for (size_t i = 0; i < lv_cap; i++) if (lv_t[i]) for (int k = 0; k < 512; k++) lv_s[lv_t[i]->w[k]].live += 8;
    FILE *f = fopen(getenv("LIVE"), "w");
    for (int i = 1; i < lv_ns; i++) { fprintf(f, "%lld %lld %lld", (long long)lv_s[i].live, (long long)lv_s[i].all, (long long)lv_s[i].n); for (int k = 0; k < LV_D; k++) fprintf(f, " %p", lv_s[i].pc[k]); fprintf(f, "\n"); }
    fclose(f);
}
'''
d=tempfile.mkdtemp(); c=d+'/x.c'; app=d+'/x'
r=subprocess.run([F,'build','-g','--emit-c',c,file,'-o',app],capture_output=True,text=True)
if r.returncode: sys.exit(r.stdout+r.stderr)
t=open(c).read()
a='TN void *tn_alloc(int64_t n) {\n    n = (n + 7) & ~(int64_t)7;\n    if (TN_LIKELY(n <= tn_end - tn_cur)) { void *p = tn_cur; tn_cur += n; TN_UNPOISON(p, n); return p; }\n    return tn_alloc_slow(n);\n}'
i=t.find('tn_alloc(int64_t n) {'); j=t.find('\n}',i); body=t[i:j]
new=body.replace('TN_UNPOISON(p, n); return p; }','TN_UNPOISON(p, n); lv_note(p, n); return p; }').replace('return tn_alloc_slow(n);','{ void *p = tn_alloc_slow(n); if (n <= 1 << 16) lv_note(p, n); return p; }')
assert new.count('lv_note')==2,body
t=HOOK+t[:i]+new+t[j:]
open(c,'w').write(t)
r=subprocess.run(['clang','-g','-O0','-fno-omit-frame-pointer','-no-pie','-fwrapv','-w',c,'-o',app,'-lm','-lpthread','-ldl'],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr[:2000])
env=dict(os.environ,LIVE=d+'/live'); r=subprocess.run([app,n],capture_output=True,text=True,env=env); 
if r.returncode: sys.exit(r.stdout+r.stderr)
S=[l.split() for l in open(d+'/live')]
pcs=sorted({hex(int(x,16)-1) for s in S for x in s[3:] if x not in('(nil)','0x0')})
o=subprocess.run(['addr2line','-f','-e',app],input='\n'.join(pcs),capture_output=True,text=True).stdout.split('\n')
name={p:(o[2*k],re.sub(r' \(disc.*','',o[2*k+1])) for k,p in enumerate(pcs)}
base=os.path.basename(file); src=open(file).read().split('\n'); T=collections.defaultdict(lambda:[0,0,0])
for s in S:
    w=[name[hex(int(x,16)-1)] for x in s[3:] if x not in('(nil)','0x0')]
    via=[f for f,l in w if '.fdg:' not in l]; at=[(l.rsplit(':',1)) for f,l in w if '.fdg:' in l]
    at=[a[1] if os.path.basename(a[0])==base else os.path.basename(a[0])+':'+a[1] for a in at][:depth]
    k=(via[0] if via else '?',' < '.join(at)); v=T[k]; v[0]+=int(s[0]); v[1]+=int(s[1]); v[2]+=int(s[2])
N=int(n); tot=sum(v[0] for v in T.values())
print(f"{base}: {tot/N:.0f} bytes a round still held, of {sum(v[1] for v in T.values())/N:.0f} made")
for (via,at),v in sorted(T.items(),key=lambda x:-x[1][0])[:22]:
    if v[0]/N<1.5: break
    l=at.split(' < ')[0]; print(f"{v[0]/N:7.1f} of {v[1]/N:7.1f}  {via:18} {at:12} {src[int(l)-1].strip()[:95] if l.isdigit() else ''}")
