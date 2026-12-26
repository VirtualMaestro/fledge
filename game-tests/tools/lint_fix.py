# `fledge lint --fix` on tests, examples and mutants of them: the output must stay the same. lint_fix.py COMPILER SEED N
import re,random,subprocess,sys,glob,os,json
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F,seed,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); W=os.path.abspath('w')
files=[f for f in glob.glob(ROOT+'/tests/ok/*.fdg')+glob.glob(ROOT+'/tests/lint/**/*.fdg',recursive=True)+glob.glob(ROOT+'/examples/**/*.fdg',recursive=True) if not re.search(r'extern fn|^link |^use "|^use (process|fs|http|sqlite|postgres|window|audio|terminal|websocket|jobs|time|crypto|random)|atomic|spawn|/tmp|target/|write_file',open(f).read(),re.M) and os.path.getsize(f)<20000]
TOK=re.compile(r'//[^\n]*|\$?@?"(?:\\.|[^"\\\n])*"|\w+|\s+|[^\w\s]+')
def sh(*a,t=15):
    try: p=subprocess.run(['bash','-c','ulimit -v 4000000; exec "$@"','x',*a],capture_output=True,text=True,errors='replace',timeout=t,stdin=subprocess.DEVNULL); return p.returncode,p.stdout+p.stderr
    except subprocess.TimeoutExpired: return 124,''
norm=lambda o: re.sub(r'"at":"[^"]*"|"ms":\d+|k\d+_\d+[a-z]?','',o)
def one(k):
    r=random.Random(seed*1000003+k); f=files[k%len(files)] if n<=len(files) else r.choice(files); src=open(f).read()
    if n>len(files):
        t=TOK.findall(src); ids=[i for i,x in enumerate(t) if re.match(r'[A-Za-z_]\w*$',x)]; words=[t[i] for i in ids]
        for _ in range(3):
            c=r.random(); i=r.choice(ids)
            if c<.6: t[i]=r.choice(words)
            elif c<.8: a=r.randrange(len(t)); b=min(len(t),a+r.randint(1,6)); t[a:b]=['']*(b-a)
            else: # drop a whole line
                s=''.join(t).split('\n'); s.pop(r.randrange(len(s))); 
            p=f'{W}/k{seed}_{k}.fdg'; open(p,'w').write(''.join(t)); 
            if '"ok":true' in sh(F,'check',p)[1]: break
        else: os.remove(p); return
        src=''.join(t)
    p=f'{W}/k{seed}_{k}.fdg'; q=f'{W}/k{seed}_{k}b.fdg'; open(p,'w').write(src); open(q,'w').write(src)
    c,o=sh(F,'lint','--fix',q); new=open(q).read(); res=None
    if 'panicked' in o or c not in(0,1): res=f'LINT {c} {o[:300]}'
    elif new!=src:
        a=[sh(F,m,p) for m in('run','test')]; b=[sh(F,m,q) for m in('run','test')]
        for x,y in zip(a,b):
            if x[0]!=124 and (x[0],norm(x[1]))!=(y[0],norm(y[1])): res=f'DIFF {x[0]} {norm(x[1])[:200]!r} -> {y[0]} {norm(y[1])[:200]!r}'
        if not res: res='same'
    if res in(None,'same'): os.remove(p); os.remove(q)
    return (k,os.path.basename(f),res) if res else None
c=0
with ThreadPoolExecutor(3) as ex:
    for x in ex.map(one,range(n)):
        if x:
            if x[2]=='same': c+=1
            else: print(*x,flush=True)
print('files',len(files),'fixed and same',c)
