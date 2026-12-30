"""mutant_programs.py COMPILER FIRST COUNT [DIR of .fdg files]: small random edits of real programs (words, numbers, operators, types,
whole lines). When `check` takes the result, run, --interpret and (REL=1 in 4) build --release must give the same, and nothing
may panic. Only programs that use no files, processes or C. J jobs, KEEP dir for the finds. CHECK=1: only that
check, fmt --check and outline do not panic or hang, much faster, on all files."""
import sys,os,re,random,subprocess,tempfile,glob,resource,concurrent.futures as cf
C,A,N=os.path.abspath(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]); D=sys.argv[4] if len(sys.argv)>4 else 'tests/ok'
J=int(os.environ.get('J','3')); KEEP=os.environ.get('KEEP','/tmp/mutants'); REL=int(os.environ.get('REL','4')); os.makedirs(KEEP,exist_ok=True)
SAFE={'math','text','sort','json','csv','html','url','encoding','unicode','random','regex','maps','sets','queue','heap','grid','vectors','bits','collections','bytes','config','time','grids','test','list','ease','noise','geometry','color','colors'}
def fine(s):
    return len(s)<9000 and 'fn main' in s and 'extern' not in s and 'link ' not in s and 'env(' not in s and 'write(' not in s.replace('json.write(','') and not re.search(r'\bread\w*\(',s.replace('json.read(','')) and 'exit(' not in s and all(u.split('/')[0] in SAFE for u in re.findall(r'^use (\S+)',s,re.M))
CHECK=os.environ.get('CHECK')
B=[(f,s) for f in sorted(glob.glob(D+'/*.fdg')) for s in [open(f,errors='replace').read()] if CHECK or fine(s)]
TOK=re.compile(r'"(?:[^"\\\n]|\\.)*"|//[^\n]*|[A-Za-z_]\w*|\d[\w.]*|\s+|[-+*/%<>=!&|?.:]+|.')
OPS=[['+','-','*','/','%','&','|','^','<<','>>'],['==','!=','<','<=','>','>='],['&&','||'],['+=','-=','*=']]
TYPES=['int','long','f64','f32','u8','i16','u32','u64','str','bool','[int]','[str]','int?','{str: int}','{int: int}']
NUMS=['0','1','2','3','7','-1','255','256','2147483647','1.5','0.0','100']
def edit(s,r):
    t=TOK.findall(s); words=[i for i,x in enumerate(t) if re.match(r'[A-Za-z_]',x)]; lines=s.split('\n')
    k=r.randrange(12)
    if not words: return s
    if k<3 and words:   # one word for another of the program
        i=r.choice(words); t[i]=t[r.choice(words)]
    elif k==3:
        n=[i for i,x in enumerate(t) if x[0].isdigit()]
        if n: t[r.choice(n)]=r.choice(NUMS)
    elif k==4:
        o=[(i,g) for i,x in enumerate(t) for g in OPS if x in g]
        if o: i,g=r.choice(o); t[i]=r.choice(g)
    elif k==5:
        o=[i for i,x in enumerate(t) if x in TYPES]
        if o: t[r.choice(o)]=r.choice(TYPES)
    elif k==6:         # a line twice, or somewhere else
        i=r.randrange(len(lines)); lines.insert(r.randrange(len(lines)+1) if r.random()<.5 else i,lines[i]); return '\n'.join(lines)
    elif k==7:
        i=r.randrange(len(lines)); del lines[i]; return '\n'.join(lines)
    elif k==8:
        i=r.randrange(len(lines)); j=r.randrange(len(lines)); lines[i],lines[j]=lines[j],lines[i]; return '\n'.join(lines)
    elif k==9:         # an argument or operand for another one
        g=[m for m in re.finditer(r'(?<=[(,=+] )[\w.\[\]]+|(?<=\()[\w.\[\]]+',s)]
        if len(g)>1: a,b=r.choice(g),r.choice(g); return s[:a.start()]+b.group()+s[a.end():]
    elif k==10:        # a word away: value, var, checked, ?
        i=r.randrange(len(t)); t[i]='' if t[i].strip() else t[i]
    elif k==11:
        i=r.choice(words); t[i]=r.choice(['copy(','value ','var ','let ','parallel ','freeze('])+t[i]+(')' if r.random()<.4 else '')
    return ''.join(t)
def lim(): resource.setrlimit(resource.RLIMIT_AS,(4<<30,4<<30)); resource.setrlimit(resource.RLIMIT_FSIZE,(200<<20,200<<20))
def run(c,d,t=20):
    try: p=subprocess.run(c,cwd=d,capture_output=True,text=True,errors='replace',timeout=t,preexec_fn=lim,stdin=subprocess.DEVNULL); return p.returncode,p.stdout+p.stderr
    except subprocess.TimeoutExpired: return 'slow',''
PANIC=re.compile(r'panicked|overflowed its stack|internal error|FDG0000|unreachable code|clang failed|Segmentation')
def norm(x):
    m=re.search(r'"code":"(FDG[013]\d+)"',x[1]); return re.sub(r'\{"ok":true,"warn[^\n]*\n?|'+r'\{"ok":false.*|\{"[a-z_]*warn.*','',x[1],flags=re.S),m and m[1]
def only_check(seed):
    r=random.Random(seed); f,s=r.choice(B)
    with tempfile.TemporaryDirectory() as d:
        for _ in range(8):
            n=edit(s,r)
            if r.random()<.4: n=edit(n,r)
            open(d+'/x.fdg','w').write(n)
            for c in (['check'],['outline'],['fmt','--check'])[:1 if r.random()<.8 else 3]:
                x=run([C]+c+['x.fdg'],d,30)
                if x[0]=='slow' or x[0]<0 or PANIC.search(x[1]) and 'no `fn main' not in x[1]: return seed,f,c[0]+' '+str(x[0])+x[1][:250],n
    return seed,f,'ok',None
def one(seed):
    if CHECK: return only_check(seed)
    r=random.Random(seed); f,s=r.choice(B)
    for _ in range(12):   # edits that still parse: check after each
        with tempfile.TemporaryDirectory() as d:
            n=s
            for _ in range(r.choice([1,1,2])): n=edit(n,r)
            if n==s: continue
            open(d+'/x.fdg','w').write(n); c=run([C,'check','x.fdg'],d)
            if c[0]=='slow' or c[0]<0 or PANIC.search(c[1]): return seed,f,'check '+str(c[0])+c[1][:200],n
            if '"ok":true' not in c[1] or 'fn main()' not in n: continue
            a=run([C,'run','--interpret','x.fdg'],d); b=run([C,'run','x.fdg'],d); bad=[]
            for m,x in (('interpret',a),('run',b)):
                if PANIC.search(x[1]) or (type(x[0])==int and x[0]<0): bad.append(f'{m} {x[0]} {x[1][-300:]}')
            big=lambda x: x[0]=='slow' or 'FDG1021' in x[1] or 'FDG1009' in x[1] or 'memory' in x[1]
            if not bad and not big(a) and not big(b) and norm(a)!=norm(b): bad.append('run differs')
            if not bad and not big(a) and r.random()*REL<1:
                e=run([C,'build','--release','x.fdg','-o','x.o'],d,120)
                if PANIC.search(e[1]) or e[0]!=0: bad.append(f'release build {e[0]} {e[1][:300]}')
                else:
                    e=run(['./x.o'],d)
                    if not big(e) and norm(e)!=norm(a): bad.append('release differs')
            if bad: return seed,f,'; '.join(bad),n
            if r.random()<.5: return seed,f,'ok',None
            s=n    # go on from here
    return seed,f,'none',None
if __name__=='__main__':
    from collections import Counter
    n=Counter(); print(len(B),'programs')
    with cf.ThreadPoolExecutor(J) as ex:
        for seed,f,x,src in ex.map(one,range(A,A+N)):
            n[x if x in('ok','none') else 'BAD']+=1
            if src is not None:
                open(f'{KEEP}/{seed}.fdg','w').write(src); print(seed,os.path.basename(f),x[:330].replace('\n',' '),flush=True)
    print(dict(n))
