#!/usr/bin/env python3
# reduce_asan.py COMPILER FILE OUT [SECONDS]: make a program smaller while release C under ASan is wrong and the interpreter is right
import sys,subprocess,tempfile,os,re,time
from concurrent.futures import ThreadPoolExecutor
F,src,out=sys.argv[1:4]; end=time.time()+float(sys.argv[4] if len(sys.argv)>4 else 100)
def sh(a,d,t=20):
    try: p=subprocess.run(a,cwd=d,capture_output=True,timeout=t,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}); return p.returncode,p.stdout
    except subprocess.TimeoutExpired: return 99,b''
def bad(lines):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg','w').write('\n'.join(lines)+'\n')
        if sh([F,'check','x.fdg'],d)[0]: return False
        r,i=sh([F,'run','--interpret','x.fdg'],d)
        if r or not i: return False
        if sh([F,'build','--release','x.fdg','-o','x','--emit-c','x.c'],d,60)[0]: return False
        if sh('clang -O0 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -fwrapv -w x.c -o a -lm -pthread -ldl'.split(),d,60)[0]: return False
        r,o=sh(['./a'],d); return r not in (0,99) or (r==0 and o!=i)
L=open(src).read().rstrip('\n').split('\n')
def block(L,i):
    if not L[i].rstrip().endswith('{'): return i+1
    n=0
    for j in range(i,len(L)):
        n+=L[j].count('{')-L[j].count('}')
        if n<=0 and j>=i: return j+1
    return i+1
ex=ThreadPoolExecutor(3)
# keep one call in main
m=next(i for i,x in enumerate(L) if x.startswith('fn main'))
calls=[i for i in range(m+1,len(L)-1)]
if len(calls)>1:
    c=[L[:m+1]+[L[i]]+L[-1:] for i in calls]
    def prune(P):
        # drop run functions that main does not call
        want=P[m+1]; o=[]; i=0
        while i<len(P):
            q=re.match(r'fn (run\d+)\(',P[i])
            if q and q[1]+'(' not in want: i=block(P,i); continue
            o.append(P[i]); i+=1
        return o
    c=[prune(x) for x in c]
    for x,b in zip(c,ex.map(bad,c)):
        if b: L=x; break
    else: print('no single call'); 
print(len(L),'lines'); 
changed=True
while changed and time.time()<end:
    changed=False; i=len(L)-1; 
    while i>=0 and time.time()<end:
        c=[]
        for k in range(3):
            j=i-k
            if j<0: break
            e=block(L,j); c.append((j,L[:j]+L[e:]))
            if e>j+1: c.append((j,L[:j]+L[j+1:e-1]+L[e:]))
        hit=None
        for (j,x),b in zip(c,ex.map(lambda q:bad(q[1]),c)):
            if b: hit=(j,x); break
        if hit: L=hit[1]; i=min(hit[0],len(L)-1); changed=True; open(out,'w').write('\n'.join(L)+'\n')
        else: i-=3
print(len(L),'lines',changed); open(out,'w').write('\n'.join(L)+'\n')
