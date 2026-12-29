#!/usr/bin/env python3
"""bytes_fuzz.py FLEDGE SEED COUNT: numbers put together from bytes of a [u8] or a str (`u64(b[i])|u64(b[i+1])<<8|..`), right ones and
nearly right ones, near both ends, and `int(long)` as an index: `run --interpret` is right; run, build --release with gcc and clang must
print the same and stop at the same line with the same error."""
import os,random,re,subprocess,sys,tempfile,concurrent.futures as cf
fl,a,n=os.path.abspath(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]); E={k:v for k,v in os.environ.items() if not k.endswith('_BASE_URL')}
def program(s):
    r=random.Random(s); c=r.choice; F=[]; M=[]
    for k in range(6):
        t=c(['int','long','u64']); w=c(['str','[u8]','[u8]']); top={'int':4}.get(t,8); m=r.randint(2,top); v=c(['i','i','i+1','o','i*2','k']); L=[]
        def ix(j):
            j+=r.random()<.03; b='i' if v=='i+1' else v
            if v=='i+1': j+=1
            return b if j==0 else f'{b}+{j}'
        def rd(j):
            x=f'b[{ix(j)}]'
            if r.random()<.04: x='z['+x[2:]
            return f'{t}({x})' if t!='int' or r.random()<.5 else x if w!='str' or t=='int' else f'int({x})'
        for j in range(m): L.append(rd(j)+(f'<<{8*(j+(r.random()<.03))}' if j else ''))
        if r.random()<.1: r.shuffle(L)
        if r.random()<.06: L.append(c(['1',f'{t}(i)']))
        e=L[0]
        for x in L[1:]: e=f'{e}|{x}' if r.random()<.93 else f'({e})|({x})'
        e=c([e]*4+[f'({e})&0xFFFF',f'({e})^{t}(i)',f'max({e}, {t}(3))']); nl=r.random()<.3
        if nl: e=e.replace('|','|\n\t\t\t',1)
        F.append(f'fn get{k}(b, z: {w}, i, o, k: int) -> {t} {{\n\tlet x = {e}\n\treturn x\n}}\n'); lo,hi=c([(0,9),(0,16),(0,12),(-1,4),(5,30)])
        B='text' if w=='str' else 'data'; sh='push(data, 7)' if r.random()<.3 else 'n += 1'
        call=f'get{k}({B}, {B}, i, i/2, {c(["0","3","i"])})'
        if r.random()<.4: # directly in the loop
            y=e.replace('b[',B+'[').replace('z[',B+'['); y=re.sub(r'\bo\b','n%5',y); y=re.sub(r'\bk\b','2',y); call=y
        M.append(f'\tfor i in {lo}..{hi} {{\n\t\tlet y = {call}\n\t\tprint({k}, i, y)\n\t\t{sh}\n\t}}\n')
    q=[]
    for k in range(3):
        t=c(['int','f64','u8','P']); lit={'int':'[3, 1, 4, 1, 5]','f64':'[0.5, 1.5, 2.5, 3.5]','u8':'[1, 2, 3]','P':'[P { x: 1, y: 2 }, P { x: 3, y: 4 }]'}[t]; d='.y' if t=='P' else ''; g=c(['at','at+1','at*2','at-1','at<<30','at<<32','at%3','-at'])
        s=f'print("q{k}", a{k}[int({g})]{d}, a{k}[int({g})+{c([0,1])}]{d})'; w=f'a{k}[int({g})]{d} = {"9" if t!="f64" else "9.5"}'
        q.append(f'\tlet a{k}: [{t}] = {lit}\n\tfor j in {c(["0..3","0..7","-1..2","2..5"])} {{\n\t\tlet at = long(j)*{c([1,1,1,2,1073741824,4294967296])}\n\t\t{c([s,w,w+chr(10)+chr(9)*2+s])}\n\t}}\n\tprint(a{k}[0]{d}, len(a{k}))\n')
    parts=M+q; r.shuffle(parts)
    return 'value struct P {\n\tx, y: int\n}\n\n'+'\n'.join(F)+'\nfn main() {\n\tvar n = int(args()[0])\n\tlet data: [u8] = map(range(0, 16+n), i => (i*37+200)%256)\n\tlet text = join(map(range(0, 14+n), i => str(i%10)), "")\n'+''.join(parts)+'}\n'
def run(c,d,**k):
    try: p=subprocess.run(c,cwd=d,capture_output=True,text=True,errors='replace',timeout=120,env={**E,**k})
    except subprocess.TimeoutExpired: return 'slow'
    t=[l for l in (p.stdout+p.stderr).splitlines() if re.search(r'"code":"FDG[13]\d+"',l)]; t=t[-1] if t else ''; f=lambda q:(lambda m:m and m[1])(re.search(q,t))
    return re.sub(r'\{"ok":false.*','',p.stdout,flags=re.S),f(r'"code":"(FDG[13]\d+)"'),f(r'"at":"([^"]*?)[-"]') or f(r'"line":(\d+)'),f(r'"message":"([^"]*)"')
def one(s):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/x.fdg','w').write(program(s)); c=subprocess.run([fl,'check','x.fdg'],cwd=d,capture_output=True,text=True)
        if '"ok":true' not in c.stdout: return s,'refused',c.stdout[:200]
        w=run([fl,'run','--interpret','x.fdg','4'],d); bad=[]
        if (r:=run([fl,'run','x.fdg','4'],d))!=w: bad.append(('run',w[1:],r[1:]))
        for cc in ('gcc','clang'):
            b=subprocess.run([fl,'build','--release','x.fdg','-o','x'+cc],cwd=d,capture_output=True,text=True,env={**E,'CC':cc})
            if b.returncode: bad.append((cc,b.stdout[-300:])); continue
            if (r:=run(['./x'+cc,'4'],d))!=w: bad.append((cc,w[1:],r[1:]))
        return s,'bad' if bad else w[1] or 'to the end',bad
if __name__=='__main__':
    import collections; k=collections.Counter()
    with cf.ThreadPoolExecutor(int(os.environ.get('J','3'))) as ex:
        for s,v,b in ex.map(one,range(a,a+n)):
            k[v]+=1
            if v=='bad' or v=='refused' and k[v]<4: print(s,v,b,flush=True)
    print(dict(k)); sys.exit(k['bad']>0)
