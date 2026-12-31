#!/usr/bin/env python3
"""gen2.py COMPILERS FROM TO MODE(asan|run|release): many small cases in one program: functions with dense data flow over few types (patterns,
variables that are set again, conditional values), and a loop each that stores what they give. AVOID=1 leaves out the known fault."""
import os,sys,random,subprocess,tempfile,resource,concurrent.futures as cf
import gen
from gen import HEAD,V,T
AVOID=os.environ.get('AVOID')
K=int(os.environ.get('K','14'))
class D(gen.G):
    def __init__(s,seed,k):
        super().__init__(f'{seed}/{k}'); s.k=k
        s.base=s.r.choice([1,2,2,3]); s.young=s.r.choice([0,0,0,0,.06])
        s.focus=s.r.sample(['U','U?','U?','E','E','[U]','Hit','Hit?','L','[Hit]','str'],s.r.randint(1,3))
        s.store_p=s.r.choice([0,0,.1,.2]); s.ch=s.r.choice([0,.05,.15])
        s.pats=0
    def v(s): s.n+=1; return f'v{s.n}'
    PART={('U','U?'):['#.target','#.target','#'],('U','[U]'):['#.pals','[#]'],('U','E'):['#.e','One(#)'],('U','U'):['#'],('U','L'):['Cons(#, w.l)'],('U','Hit?'):['w.ho'],('Hit','U'):['#.u'],('Hit','U?'):['#.u','#.u.target'],('Hit','Hit'):['#'],('Hit','Hit?'):['#'],('Hit','E'):['Bag(#)','One(#.u)'],('[U]','E'):['Lst(#)'],('[U]','[U]'):['#','copy(#)','#[..len(#)/2]'],('L','L'):['#'],('E','E'):['#'],('str','str'):['#'],('str','E'):['Say(#)'],('Hit','[Hit]'):['[#]'],('U','str'):['#.name'],('Hit','str'):['#.s'],('U?','U?'):['#'],('U?','U'):['(# ?? w.sel)'],('Hit?','Hit?'):['#'],('Hit?','Hit'):['(# ?? w.hit)'],('[Hit]','[Hit]'):['#','copy(#)']}
    def ex(s,t,env,d=None):
        # mostly made of a variable, the last ones first
        if s.r.random()<.6:
            c=[(a,q) for a,q,_ in env if (q,t) in s.PART and a not in ('u',)]
            if c:
                a,q=s.r.choice(c[-3:]); return s.r.choice(s.PART[q,t]).replace('#',a)
        return super().ex(t,env,d)
    def cond(s): return f'(i*{s.r.choice([3,5,7])}/{s.r.choice([2,3])}+{s.r.randint(0,3)})%{s.r.choice([2,2,3])} == 0'
    def inner(s,env,new,ind,d,ret):
        # what a pattern gave goes into a variable from outside
        ms=[(a,t) for a,t,m in env if m]; r=s.r
        for _ in range(4):
            if not ms: break
            a,t=r.choice(ms); c=[(b,q) for b,q in new if (q,t) in s.PART]
            if c and r.random()<.85:
                b,q=r.choice(c); return [f'{ind}{a} = {r.choice(s.PART[q,t]).replace("#",b)}']+(s.dense(env+[(b,q,False) for b,q in new],ind,d,ret,1) if r.random()<.25 else [])
        l=s.dense(env+[(b,q,False) for b,q in new],ind,d,ret,1)
        if ret and r.random()<.35: l.append(f'{ind}return {s.ex(ret,env+[(b,q,False) for b,q in new])}')
        return l
    def dense(s,env,ind,d,ret,n):
        env=env if d==0 else list(env); r=s.r; l=[]; sub=ind+T
        for _ in range(n):
            x=r.random(); ms=[(a,t) for a,t,m in env if m]
            pats=[(a,t) for a,t,_ in env if t in('U?','E','Hit?','L') and a[0]=='v']
            if x<.3 or not env:
                t=s.ty(); a=s.v(); m=r.random()<.65
                l.append(f'{ind}{"var" if m else "let"} {a}: {t} = {s.ex(t,env)}'); env.append((a,t,m))
            elif x<.55 and ms:
                a,t=r.choice(ms); y=f'{a} = {s.ex(t,env)}'
                l.append(ind+(y if r.random()<.5 else f'if {s.cond()} {{ {y} }}'))
            elif x<.8 and pats and d<3:
                a,t=r.choice(pats)
                if AVOID: env[:]=[e for e in env if e[0]!=a]
                b=s.v()
                if t in('U?','Hit?'):
                    l+=[f'{ind}if let {b} = {a} {{']+s.inner(env,[(b,t[:-1])],sub,d+1,ret)+[ind+'}']
                elif t=='L':
                    l+=[f'{ind}match {a} {{',f'{sub}Cons({b}, {b}t) => {{']+s.inner(env,[(b,'U')]+([] if AVOID else [(b+'t','L')]),sub+T,d+1,ret)+[sub+'}',f'{sub}Nil => {{}}',ind+'}']
                else:
                    arms=[]
                    for pat,q in (('One(#)',[('#','U')]),('Two(#, #s)',[('#','U'),('#s','str')]),('Lst(#)',[('#','[U]')]),('Bag(#)',[('#','Hit')]),('Ints(#)',[('#','[int]')]))+(() if AVOID else (('In(#, _)',[('#','E')]),)):
                        if r.random()<.5: arms+=[f'{sub}{pat.replace("#",b)} => {{']+s.inner(env,[(z.replace('#',b),y) for z,y in q],sub+T,d+1,ret)+[sub+'}']
                    l+=[f'{ind}match {a} {{']+arms+[f'{sub}_ => {{}}',ind+'}']
            elif x<.84 and ms and d<2:
                b=s.v(); l+=[f'{ind}for {b} in {r.choice(["w.us","w.us","w.sel.pals","w.near"])} {{']
                a,t=r.choice(ms); l+=[f'{sub}if {b}.hp > i%{r.randint(3,9)} {{ {a} = {s.ex(t,env+[(b,"U",False)]*3)} }}',ind+'}']
            elif x<(.86 if type(s).__name__=="F" else .9) and d<3:
                l+=[f'{ind}if {s.cond()} {{']+s.dense(env,sub,d+1,ret,r.randint(1,2))+([f'{sub}return {s.ex(ret,env)}'] if ret and r.random()<.5 else [])+[ind+'}']
            elif r.random()<s.store_p: l+=s.store(env,ind)
            elif r.random()<s.ch:
                c=[(a,t) for a,t,_ in env if t in('U','[U]','Hit','[Hit]')]
                if c: a,t=r.choice(c); l+=s.change(a,t,env,ind)
        return l or [f'{ind}let q{s.v()} = i']
    def func(s,j):
        r=s.r; t=s.ty(); ex=[s.ty() for _ in range(r.choice([0,0,0,1]))]
        env=[('u','U',False)]+[(f'p{a}',q,False) for a,q in enumerate(ex)]
        l=s.dense(env,T,0,t,r.randint(1,6)); c=s.vs(env,t)
        l.append(f'{T}return {r.choice(c) if c and r.random()<.8 else s.ex(t,env)}')
        n=f'f{s.k}_{j}'
        s.out.append(f'fn {n}(w: W, u: U, i: int{"".join(f", p{a}: {q}" for a,q in enumerate(ex))}) -> {t} {{\n'+'\n'.join(l)+'\n}\n'); s.f.append((n,t,ex))
    def case(s):
        r=s.r
        for j in range(r.randint(2,3)): s.func(j)
        body=[]; ind=T*2; env=[]; pre=[]
        if r.random()<.3:
            t=s.ty(); a=s.v(); z={'U':'w.sel','U?':'none','E':'Non','[U]':'[]','Hit':'w.hit','Hit?':'none','L':'Nil','[Hit]':'[]','str':'"o"','[int]':'[]'}[t]
            pre=[f'{T}var {a}: {t} = {z}']; env.append((a,t,True))
        for _ in range(r.randint(1,2)):
            f=r.choice(s.f); a,b=s.place(f[1],env); c=s.call(f,env,2)
            if r.random()<.6: body.append(f'{ind}{a}{c}{b}')
            else:
                n=s.v(); body.append(f'{ind}let {n}: {f[1]} = {c}'); e2=env+[(n,f[1],False)]
                if r.random()<.4: body+=s.change(n,f[1],e2,ind)
                body.append(f'{ind}{a}{n}{b}')
                if r.random()<.4: body+=s.change(n,f[1],e2,ind)
                if not AVOID: env=e2
        if r.random()<.25: body+=s.dense(list(env),ind,1,None,r.randint(1,4))
        elif r.random()<.5: body+=s.store([],ind)
        if env and r.random()<.7: body.append(f'{ind}{env[0][0]} = {s.ex(env[0][1],[])}') if pre else None
        t=''.join(f'{ind}print({ {"U":"hu(@, 2)","[U]":"ha(@)","E":"he(@, 2)","L":"hl(@, 0)","Hit":"hh(@)","str":"hs(@)","[int]":"hi(@)"}.get(env[0][1],"0").replace("@",env[0][0])})\n' for _ in pre[:1])
        s.out.append(f'fn run{s.k}(w: W) {{\n'+''.join(x+'\n' for x in pre)+f'{T}for i in 0..9 {{\n{ind}let was = junk(i)+hw(w)\n{t}'+'\n'.join(body)+f'\n{ind}print(was+hw(w))\n{t}{T}}}\n}}\n')
        return ''.join(s.out)
def prog(seed,only=None):
    ks=range(K) if only is None else [only]
    j=HEAD.replace('range(0, 14)','range(0, i*5%9+9)')
    return j+''.join(D(seed,k).case() for k in ks)+'fn main() {\n'+''.join(f'\tprint("case {k}")\n\trun{k}(world())\n' for k in ks)+'}\n'
def sh(c,d,t=30):
    try:
        r=subprocess.run(c,cwd=d,capture_output=True,text=True,errors='replace',timeout=t,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0')); return r.returncode,r.stdout,r.stderr[:600]
    except subprocess.TimeoutExpired: return 'slow','',''
def test(CS,seed,MODE,only=None):
    out=[]
    with tempfile.TemporaryDirectory(dir='/tmp/claude-0/s/906597951745/scratchpad/rev14') as d:
        open(d+'/x.fdg','w').write(prog(seed,only))
        w=sh([V+CS[0],'run','--interpret','x.fdg'],d)
        if '"errors"' in w[1]: return ['refused '+w[1][:400]]
        if w[0]: return ['stopped '+str(w[0])+w[2][:200]+w[1][-40:]]
        seen={}
        for c in CS:
            if MODE=='run': g=sh([V+c,'run','x.fdg'],d)
            else:
                b=sh([V+c,'build','--release','x.fdg','-o','x','--emit-c','x.c'],d,90)
                if b[0]: out.append('WRONG build '+c+b[1][:200]); continue
                code=open(d+'/x.c').read()
                if code in seen or c=='last' and MODE=='asan': seen.setdefault(code,c); continue
                seen[code]=c
                if MODE=='asan':
                    b=sh(['clang','-O0','-fwrapv','-fsanitize=address','-w','x.c','-o','x','-lm','-pthread'],d,90)
                    if b[0]: return ['refused clang '+b[2]]
                g=sh([d+'/x'],d)
            if g[0]=='slow': out.append('slow'); continue
            if g[:2]!=w[:2]:
                gl,wl=g[1].split('\n'),w[1].split('\n'); i=next((i for i in range(min(len(gl),len(wl))) if gl[i]!=wl[i]),len(gl)-1); case=[x for x in wl[:i+1] if x.startswith('case')]
                out.append(f'WRONG {c} {g[0]} last printed {case[-1:]} {g[2][:260]!r}')
    return out
if __name__=='__main__':
    CS=sys.argv[1].split(','); A,B=int(sys.argv[2]),int((sys.argv+['0'])[3]); MODE=(sys.argv+['','run'])[4] if len(sys.argv)>4 else 'run'
    if os.environ.get('SHOW'): print(prog(A,int(os.environ['ONLY']) if 'ONLY' in os.environ else None)); sys.exit()
    n={}
    with cf.ThreadPoolExecutor(int(os.environ.get('J','1'))) as x:
        for seed,r in x.map(lambda z:(z,test(CS,z,MODE)),range(A,B)):
            k=r[0].split()[0] if r else 'ok'; n[k]=n.get(k,0)+1
            if r: print(seed,' && '.join(r)[:900],flush=True)
            if seed%20==0: print('..',seed,n,flush=True)
    print(n)
