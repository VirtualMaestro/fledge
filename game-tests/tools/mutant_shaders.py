"""mutant_shaders.py COMPILER FIRST COUNT DIR...: small random edits of shader programs (.fdg with an entry point in DIRs). When `check` takes
the result, each target must write code or give an error of its own: no internal error, no panic, no hang. SPIR-V goes through
spirv-val and GLSL through glslangValidator. J jobs, KEEP dir for the finds. COUNT 0: the programs as they are."""
import sys,os,re,random,subprocess,tempfile,glob,json,concurrent.futures as cf
C,A,N=os.path.abspath(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])
J=int(os.environ.get('J','3')); KEEP=os.environ.get('KEEP','/tmp/mutant_shaders'); os.makedirs(KEEP,exist_ok=True)
B=[(f,s) for d in sys.argv[4:] for f in sorted(glob.glob(d+'/*.fdg')) for s in [open(f).read()] if re.search(r'^@(compute|vertex|fragment|mesh)',s,re.M) and len(s)<12000]
TOK=re.compile(r'"(?:[^"\\\n]|\\.)*"|//[^\n]*|[A-Za-z_]\w*|\d[\w.]*|\s+|[-+*/%<>=!&|?.:]+|.')
OPS=[['+','-','*','/','%','&','|','^','<<','>>'],['==','!=','<','<=','>','>='],['&&','||'],['+=','-=','*=','<<=','>>=','&=','|=','^=','=']]
TYPES=['int','long','float','u32','u64','f16','bool','vec2','vec3','vec4','ivec2','ivec3','ivec4','uvec2','uvec3','uvec4','mat3','mat4','hvec2','hvec4']
NUMS=['0','1','2','3','7','-1','31','32','2147483647','1.5','0.0','-0.0','1000000.0','u32(1)','u32(4294967295)','true']
BUILT=['min','max','abs','clamp','sign','floor','sqrt','dot','length','normalize','mix','select','cross','fract','step','smoothstep','reflect','int','float','u32','long','bitcast_int','bitcast_float','any','all','transpose','pow','exp','sin','dFdx','fwidth','count_ones','reverse_bits']
def edit(s,r):
    t=TOK.findall(s); words=[i for i,x in enumerate(t) if re.match(r'[A-Za-z_]',x)]; lines=s.split('\n'); k=r.randrange(14)
    if k<3: i=r.choice(words); t[i]=t[r.choice(words)]
    elif k in(3,4):
        n=[i for i,x in enumerate(t) if x[0].isdigit()]
        if n: t[r.choice(n)]=r.choice(NUMS)
    elif k in(5,6):
        o=[(i,g) for i,x in enumerate(t) for g in OPS if x in g]
        if o: i,g=r.choice(o); t[i]=r.choice(g)
    elif k in(7,8):
        o=[i for i,x in enumerate(t) if x in TYPES]
        if o: t[r.choice(o)]=r.choice(TYPES)
    elif k==9:
        o=[i for i,x in enumerate(t) if x in BUILT]
        if o: t[r.choice(o)]=r.choice(BUILT)
    elif k==10:   # a swizzle or a lane
        o=[i for i,x in enumerate(t) if i and t[i-1]=='.' and re.fullmatch('[xyzw]{1,4}',x)]
        if o: t[r.choice(o)]=''.join(r.choice('xyzw') for _ in range(r.randint(1,4)))
    elif k==11: i=r.randrange(len(lines)); lines.insert(r.randrange(len(lines)),lines[i]); return '\n'.join(lines)
    elif k==12: del lines[r.randrange(len(lines))]; return '\n'.join(lines)
    else:
        o=[i for i,x in enumerate(lines) if ' = ' in x and x.startswith('\t')]
        if len(o)>1: a,b=r.choice(o),r.choice(o); lines[a]=lines[a].split(' = ')[0]+' = '+lines[b].split(' = ',1)[1]; return '\n'.join(lines)
    return ''.join(t)
def run(c,t=30):
    try: p=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=t); return p.returncode,p.stdout+p.stderr
    except subprocess.TimeoutExpired: return 'hang',''
def look(f,d):
    rc,o=run([C,'check',f])
    if rc=='hang' or 'panicked' in o or 'internal error' in o: return 'check',o[:300]
    if rc: return None,'refused'
    good=0
    for t in ['spirv','hlsl','msl','hlsl50','glsl','wgsl']:
        out=d+'/o.'+t; rc,o=run([C,'shader','--target',t,f,'-o',out])
        if rc=='hang' or 'panicked' in o or 'internal error' in o or (rc and rc not in(1,2)): return t,o[:500]
        if rc: continue
        good+=1
        if t=='spirv':
            rc,o=run(['spirv-val','--target-env','vulkan1.3','--scalar-block-layout',out])
            if rc and 'PrimitiveTriangleIndicesEXT-07054' not in o: return 'spirv-val',o[:300] # spirv-val 2025.1 is wrong there
        if t=='glsl':
            for x in re.split(r'(?=^#version )',open(out).read(),flags=re.M):
                m=re.search(r'// fledge entry \S+ (\w+)',x); st={'vertex':'vert','fragment':'frag','compute':'comp'}.get(m and m[1])
                if not st: continue
                p=f'{d}/g.{st}'; open(p,'w').write(x); rc,o=run(['glslangValidator',p])
                if rc: return 'glslang',o[:400]
    return None,'ok' if good else 'no target'
def one(seed):
    r=random.Random(seed)
    if N: f,s=r.choice(B); 
    else: f,s=B[seed]
    if N:
        for _ in range(r.choice([1,1,2,3])): s=edit(s,r)
    with tempfile.TemporaryDirectory() as d:
        p=d+'/'+os.path.basename(f); open(p,'w').write(s)
        w,o=look(p,d)
        if w: open(f'{KEEP}/{seed}.fdg','w').write(s)
        return seed,os.path.basename(f),w,o
if __name__=='__main__':
    n={}
    with cf.ThreadPoolExecutor(J) as ex:
        for seed,f,w,o in ex.map(one,range(A,A+N) if N else range(len(B))):
            n[w or o]=n.get(w or o,0)+1
            if w: print(seed,f,w,json.dumps(o)[:420],flush=True)
    print(n)
