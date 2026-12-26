# random compute shaders: the CPU (fledge run) against SPIR-V on lavapipe
# shader_fuzz.py COMPILER SEED N; needs vkrun next to it (cc vkrun.c -o vkrun -lvulkan), lavapipe, glslangValidator
import random,subprocess,sys,os,struct,math
from concurrent.futures import ThreadPoolExecutor
F,seed,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); H=os.path.dirname(os.path.abspath(__file__)); W=H+'/w'; os.makedirs(W,exist_ok=True)
env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1')
INV=8
class G:
    def __init__(s,r): s.r=r; s.vars=[]; s.n=0; s.fns=[]; s.depth=0; s.loop=0; s.pure=False
    def name(s): s.n+=1; return f'v{s.n}'
    def pick(s,t,mut=False):
        c=[v for v,ty,m in s.vars if ty==t and (m or not mut)]; return s.r.choice(c) if c else None
    def lit(s,t):
        r=s.r
        if t=='int': return str(r.choice([0,1,2,3,7,-1,-5,100,255,-1000,r.randint(-50,50)])) 
        if t=='u32': return f'u32({r.choice([0,1,2,3,31,255,65535,4294967295,2147483648,r.randint(0,99)])})'
        if t=='float': return r.choice(['0.0','1.0','0.5','2.0','-1.5','3.25','-0.25','10.0','-7.0'])
        if t=='bool': return r.choice(['true','false'])
        k=int(t[-1]); b={'i':'int','u':'u32','v':'float','b':'bool'}[t[0]]
        return f'{t}({", ".join(s.lit(b) for _ in range(k))})'
    def e(s,t,d):
        r=s.r
        if d<=0 or r.random()<.12:
            v=s.pick(t)
            if v and r.random()<.8: return v
            return s.lit(t)
        E=lambda t,k=1: s.e(t,d-k)
        V=lambda t: s.pick(t) or {'int':'(arr[1]+1)','u32':'u32(arr[1]&255)','float':'st.a'}[t]
        C=lambda: E('bool') if r.random()<.6 else f'({E("int")}<arr[2])'
        o=[]
        fn=[f for f in s.fns if f[2]==t]
        if fn and r.random()<.2:
            f=r.choice(fn); return f'{f[0]}({", ".join(E(a) for a in f[1])})'
        if t=='int':
            o=[lambda:f'({E(t)}&1023)',lambda:f'({E(t)}+{E(t)})',lambda:f'({E(t)}-{E(t)})',lambda:f'(({E(t)}&255)*({E(t)}&63))',lambda:f'({E(t)}/{r.choice([1,2,3,7,-3,16])})',lambda:f'({E(t)}%{r.choice([1,2,3,7,-3,16])})',
               lambda:f'({E(t)}>>{r.randint(0,31)})',lambda:f'(({E(t)}&255)<<{r.randint(0,12)})',lambda:f'({E(t)}^{E(t)})',lambda:f'({E(t)}|{E(t)})',lambda:f'select({E(t)}, {E(t)}, {C()})',
               lambda:f'min({E(t)}, {E(t)})',lambda:f'max({E(t)}, {E(t)})',lambda:f'clamp({E(t)}, {E(t)}&15, ({E(t)}&15)+16)',lambda:f'abs({E(t)}&65535)',lambda:f'sign({E(t)})',lambda:f'(-({E(t)}&4095))',lambda:f'({E("ivec3")}).{r.choice("xyz")}',lambda:f'({E("ivec2")})[{E("int")}&1]',
               lambda:f'int({E("float")})',lambda:f'int({E("u32")}&u32(65535))',lambda:f'int({C()})',lambda:f'count_ones({V(t)})',lambda:f'count_trailing_zeros({V(t)})',lambda:f'count_leading_zeros({V(t)})',lambda:f'reverse_bits({V(t)})',lambda:f'bitcast_int({V("float")})',lambda:f'bitcast_int({V("u32")})',lambda:f'xs[{E("int")}&15]',lambda:f'(~{E(t)})',lambda:f'arr[{E("int")}&3]']
        elif t=='u32':
            o=[lambda:f'({E(t)}&u32(1023))',lambda:f'(({E(t)}&u32(65535))+({E(t)}&u32(65535)))',lambda:f'(({E(t)}|u32(65536))-({E(t)}&u32(255)))',lambda:f'(({E(t)}&u32(255))*({E(t)}&u32(255)))',lambda:f'({E(t)}/u32({r.choice([1,2,3,7,16])}))',lambda:f'({E(t)}%u32({r.choice([1,2,3,7,16])}))',
               lambda:f'({E(t)}>>{r.randint(0,31)})',lambda:f'(({E(t)}&u32(255))<<{r.randint(0,12)})',lambda:f'({E(t)}^{E(t)})',lambda:f'({E(t)}|{E(t)})',lambda:f'select({E(t)}, {E(t)}, {C()})',lambda:f'min({E(t)}, {E(t)})',lambda:f'max({E(t)}, {E(t)})',
               lambda:f'({E("uvec2")}).{r.choice("xy")}',lambda:f'u32({E("int")}&65535)',lambda:f'bitcast_u32({V("int")})',lambda:f'bitcast_u32({V("float")})',lambda:f'reverse_bits({V(t)})',lambda:f'count_ones({V(t)})',lambda:f'u32({C()})',lambda:f'count_leading_zeros({V(t)})']
        elif t=='float':
            o=[lambda:f'({E(t)}+{E(t)})',lambda:f'({E(t)}-{E(t)})',lambda:f'(clamp({E(t)}, -64.0, 64.0)*clamp({E(t)}, -8.0, 8.0))',lambda:f'({E(t)}/{r.choice(["2.0","-4.0","0.5"])})',lambda:f'(-{E(t)})',lambda:f'select({E(t)}, {E(t)}, {C()})',
               lambda:f'{r.choice(["min","max","step"])}({E(t)}, {E(t)})',lambda:f'{r.choice(["abs","floor","ceil","fract","trunc","sign","saturate"])}({E(t)})',lambda:f'mix({E(t)}, {E(t)}, 0.5)',lambda:f'({E("vec2")}).{r.choice("xyrg")}',lambda:f'({E("vec3")}).{r.choice("xyzrgb")}',lambda:f'({E("vec4")})[{E("int")}&3]',
               lambda:f'float({E("int")}&65535)',lambda:f'float({E("u32")}&u32(65535))',lambda:f'float({C()})',lambda:f'dot(clamp({E("vec3")}, -8.0, 8.0), clamp({E("vec3")}, -8.0, 8.0))',lambda:f'fs[{E("int")}&15]',lambda:f'(m[{E("int")}&1]).{r.choice("xy")}',lambda:f'st.{r.choice(["a","v.x","v.zy.x"])}',lambda:f'fma({r.choice(["2.0","0.5"])}, clamp({E(t)}, -64.0, 64.0), {E(t)})',lambda:f'clamp({E(t)}, -2.0, 5.5)']
        elif t=='bool':
            q=r.choice(['int','u32','float']); o=[lambda:f'({E(q)}{r.choice(["<","<=",">",">=","==","!="])}{E(q)})']*4+[lambda:f'({E(t)}&&{E(t)})',lambda:f'({E(t)}||{E(t)})',lambda:f'!{E(t)}',lambda:f'({E(t)}=={E(t)})',lambda:f'st.b']
            if not o: pass
        else:
            k=int(t[-1]); b={'i':'int','u':'u32','v':'float'}[t[0]]; sw='xyzw'
            o=[lambda:f'{t}({", ".join(E(b) for _ in range(k))})',lambda:f'{t}({E(b)})',lambda:f'({E(t[:-1]+"4" if False else t)}).{"".join(r.choice(sw[:k]) for _ in range(k))}',lambda:f'min({E(t)}, {E(t)})',lambda:f'max({E(t)}, {E(t)})',lambda:f'select({E(t)}, {E(t)}, {C()})']
            if k>2: o+=[lambda:f'{t}({E(t[:-1]+"2")}, {", ".join(E(b) for _ in range(k-2))})',lambda:f'{t}({E(b)}, {E(t[:-1]+str(k-1))})']
            if b=='float': o+=[lambda:f'({E(t)}+{E(t)})',lambda:f'({E(t)}-{E(b)})',lambda:f'smoothstep({t}(0.0), {t}(2.0), {E(t)})',lambda:f'({E(b)}+{E(t)})',lambda:f'(clamp({E(t)}, -64.0, 64.0)*{r.choice(["2.0","-0.5","3.0"])})',lambda:f'(-{E(t)})',lambda:f'{r.choice(["abs","floor","ceil","fract","trunc","sign","saturate"])}({E(t)})',lambda:f'step({E(b)}, {E(t)})',lambda:f'mix({E(t)}, {E(t)}, 0.5)',lambda:f'{t}(clamp({E("ivec"+str(k))}, -65535, 65535))']+([lambda:f'(m*clamp({E(t)}, -8.0, 8.0))',lambda:f'(clamp({E(t)}, -8.0, 8.0)*m)',lambda:f'm[{E("int")}&1]'] if k==2 else [lambda:f'st.v',lambda:f'cross(clamp({E(t)}, -8.0, 8.0), clamp({E(t)}, -8.0, 8.0))'] if k==3 else [])
            else: 
                z='ivec' if b=='int' else 'uvec'; c=(lambda v: ", ".join([str(v) if b=="int" else f"u32({v})"]*k))
                cl=(lambda m: f'clamp({E(t)}, {-m if b=="int" else "u32(0)"}, {m if b=="int" else f"u32({m})"})')
                o+=[lambda:f'({cl(255)}+{cl(999)})',lambda:f'({cl(255)}*{cl(63)})',lambda:f'({E(t)}%{t}({c(r.choice([3,7,16]))}))',lambda:f'({E(t)}/{t}({c(r.choice([3,7,16]))}))',lambda:f'({cl(99)}*{c(3).split(",")[0]})']
        return r.choice(o)()
    def T(s): return s.r.choice(['int']*4+['u32']*2+['float']*4+['bool']+['vec2','vec3','vec4','ivec2','ivec3','uvec2','ivec4','uvec3'])
    def block(s,ind,d,ret=None):
        r=s.r; o=[]; save=len(s.vars); p='\t'*ind
        for _ in range(r.randint(1,5)):
            c=r.random()
            if c<.3:
                t=s.T(); e=s.e(t,3); v=s.name(); m=r.random()<.7; o.append(f'{p}{"var" if m else "let"} {v} = {e}'); s.vars.append((v,t,m))
            elif c<.62:
                t=s.T(); v=s.pick(t,True)
                if not v: continue
                if t[-1] in '234' and t!='u32' and r.random()<.5:
                    b={'i':'int','u':'u32','v':'float'}[t[0]]; k=int(t[-1])
                    if r.random()<.5: o.append(f'{p}{v}.{r.choice("xyzw"[:k])} = {s.e(b,3)}')
                    elif r.random()<.5: o.append(f'{p}{v}[{s.e("int",1)}&1] = {s.e(b,2)}')
                    else: a=r.sample("xyzw"[:k],2); o.append(f'{p}{v}.{"".join(a)} = {s.e(t[:-1]+"2",2)}')
                else: o.append(f'{p}{v} = {s.e(t,4)}')
            elif c<.68: o.append(f'{p}arr[{s.e("int",2)}&3] = {s.e("int",3)}')
            elif c<.72: o.append(f'{p}{r.choice(["st.a = "+s.e("float",3),"st.v = "+s.e("vec3",2),"st.v.y = "+s.e("float",2),"st.b = "+s.e("bool",2),"m[1] = "+s.e("vec2",2)])}')
            elif c<.84 and d>0:
                o.append(f'{p}if {s.e("bool",3)} {{'); o+=s.block(ind+1,d-1,ret); 
                if r.random()<.5: o.append(p+'} else {'); o+=s.block(ind+1,d-1,ret)
                o.append(p+'}')
            elif c<.92 and d>0:
                v=s.name(); s.loop+=1
                if r.random()<.5: o.append(f'{p}for {v} in {r.randint(-2,1)}..{r.choice([str(r.randint(0,5)),"("+s.e("int",2)+"&3)"])} {{'); s.vars.append((v,'int',False)); o+=s.block(ind+1,d-1,ret); s.vars=[x for x in s.vars if x[0]!=v]
                else: o.append(f'{p}var {v} = 0\n{p}while {v}<{r.randint(1,5)}&&{s.e("bool",2)} {{\n{p}\t{v} += 1'); s.vars.append((v,'int',False)); o+=s.block(ind+1,d-1,ret)
                s.loop-=1; o.append(p+'}')
            elif c<.96 and s.loop: o.append(f'{p}if {s.e("bool",2)} {{ {r.choice(["break","continue"])} }}')
            elif ret and d<2: o.append(f'{p}if {s.e("bool",2)} {{ return {s.e(ret,2)} }}')
        del s.vars[save:]
        return o or [p+'arr[0] = 1']
COMMON=['\tvar arr = array(4, 3)','\tvar m = mat2(vec2(1.0, 2.0), vec2(-0.5, 3.0))','\tvar st = St { a: 1.5, v: vec3(1.0, -2.0, 0.5), b: true }']
def gen(k):
    r=random.Random(seed*100003+k); g=G(r); out=['struct St {\n\ta: float\n\tv: vec3\n\tb: bool\n}\n']
    fns=[]
    for i in range(r.randint(0,3)):
        ps=[g.T() for _ in range(r.randint(1,3))]; t=g.T(); g.vars=[(f'p{j}',q,False) for j,q in enumerate(ps)]; g.loop=0
        b=COMMON[:]+g.block(1,2,t)+[f'\treturn {g.e(t,3)}']
        f=f'fn f{i}(xs: [int], fs: [float], {", ".join(f"p{j}: {q}" for j,q in enumerate(ps))}) -> {t} {{\n'+'\n'.join(b)+'\n}\n'; out.append(f); g.fns.append((f'f{i}',ps,t))
    g.vars=[('i','int',False)]; g.loop=0
    b=COMMON[:]+['\tlet i = int(id.x)']
    for f,ps,t in g.fns: b.append(f'\tlet r{f} = {f}({", ".join(g.e(a,2) for a in ps)})')
    # variables that live to the end
    for t in ['int','u32','float','vec3','ivec2','vec2','uvec2','vec4','bool']:
        v=g.name(); b.append(f'\tvar {v} = {g.e(t,2)}'); g.vars.append((v,t,True))
    for _ in range(3): b+=g.block(1,2)
    N=16; ie=['arr[0]+0','arr[1]+0','arr[2]+0','arr[3]+0']; fe=['st.a','st.v.x','st.v.y','st.v.z','m[0].x','m[1].y']
    for v,t,_ in g.vars:
        if t=='int': ie.append(v)
        elif t=='u32': ie.append(f'bitcast_int({v})')
        elif t=='float': fe.append(v)
        elif t=='bool': ie.append(f'int({v})')
        elif t[0]=='v': fe+= [f'{v}.{c}' for c in 'xyzw'[:int(t[-1])]]
        elif t[0]=='i': ie+= [f'{v}.{c}' for c in 'xyzw'[:int(t[-1])]]
        else: ie+= [f'bitcast_int({v}.{c})' for c in 'xyzw'[:int(t[-1])]]
    ie=ie[:N]; fe=fe[-N:]
    b+=[f'\tiout[i*{N}+{j}] = {x}' for j,x in enumerate(ie)]+[f'\tfout[i*{N}+{j}] = {x}' for j,x in enumerate(fe)]
    out.append('@compute(1)\nfn go(@builtin(global_invocation_id) id: uvec3, xs: [int], fs: [float], iout: [int], fout: [float]) {\n'+'\n'.join(b)+'\n}\n')
    xs=[r.choice([0,1,-1,7,1000,-255,r.randint(-9999,9999)]) for _ in range(16)]; fs=[r.randint(-64,64)/8 for _ in range(16)]
    src='\n'.join(out)
    import re
    src=re.sub(r'\b(f\d)\((?!xs: )',r'\1(xs, fs, ',src)
    src+=f'''
fn main() {{
	let xs = {json(xs)}
	let fs: [float] = {json(fs)}
	let iout: [int] = array({INV*N}, 0)
	let fout: [float] = array({INV*N}, 0.0)
	for i in 0..{INV} {{ go(uvec3(u32(i), 0, 0), xs, fs, iout, fout) }}
	for x in iout {{ print(x) }}
	for x in fout {{ print(bitcast_int(x)) }}
}}
'''
    return src,xs,fs,N
json=lambda a:'['+', '.join(map(str,a))+']'
def sh(*a,t=60):
    try: p=subprocess.run(['bash','-c','ulimit -v 6000000; exec "$@"','x',*a],capture_output=True,text=True,errors='replace',timeout=t,env=env); return p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired: return 124,'','timeout'
def one(k):
    src,xs,fs,N=gen(k); b=f'{W}/s{seed}_{k}'; p=b+'.fdg'; open(p,'w').write(src)
    def end(x,keep=True):
        for e in ['.hlsl','.glsl','.msl','.spv','.xs','.fs','.io','.fo']+([] if keep else ['.fdg']):
            if os.path.exists(b+e): os.remove(b+e)
        return k,x
    c,o,e=sh(F,'run',p)
    if c==1 or 'errors' in o[:40]: return end('CHECK '+o[:400])
    if c: return end('stop',False) if 'FDG1' in e+o else end(f'RUN {c} {(o+e)[:300]}')
    want=list(map(int,o.split()))
    c,o,e=sh(F,'shader',p,'--target','spirv','-o',b+'.spv')
    if c: return end('SHADER '+(o+e)[:400])
    c,o,e=sh('spirv-val',b+'.spv')
    if c: return end('VAL '+(o+e)[:400])
    for tg,cmd in (('hlsl',['glslangValidator','-D','-S','comp','-e','go','-V','--target-env','vulkan1.1','-o','/dev/null']),('glsl',['glslangValidator','-S','comp']),('msl',None)):
        c,o,e=sh(F,'shader',p,'--target',tg,'-o',b+'.'+tg)
        if c: return end(tg.upper()+'GEN '+(o+e)[:400])
        if cmd:
            c,o,e=sh(*cmd,b+'.'+tg)
            if c: return end(tg.upper()+' '+(o+e)[:600])
    open(b+'.xs','wb').write(struct.pack('16i',*xs)); open(b+'.fs','wb').write(struct.pack('16f',*fs)); open(b+'.io','wb').write(bytes(4*INV*N)); open(b+'.fo','wb').write(bytes(4*INV*N))
    c,o,e=sh(H+'/vkrun',b+'.spv','go',str(INV),*[f's:{b}.{x}' for x in('xs','fs','io','fo')])
    if c: return end(f'VK {c} {(o+e)[:300]}')
    got=list(struct.unpack(f'{INV*N}i',open(b+'.io','rb').read())+struct.unpack(f'{INV*N}i',open(b+'.fo','rb').read()))
    d=[]
    f=lambda x: struct.unpack('f',struct.pack('i',x))[0]
    for i,(a,g) in enumerate(zip(want,got)):
        if a!=g:
            if i>=INV*N:
                x,y=f(a),f(g)
                if x==y or (x!=x and y!=y) or abs(x-y)<=1e-4*max(1,abs(x)): continue
                d.append(f'f[{(i-INV*N)//N}][{i%N}] cpu {x} gpu {y}')
            else: d.append(f'i[{i//N}][{i%N}] cpu {a} gpu {g}')
    return end(f'DIFF {len(d)}: '+'; '.join(d[:3])) if d else end('ok',False)
if __name__=='__main__':
    if len(sys.argv)>4: print(gen(int(sys.argv[4]))[0]); sys.exit()
    cnt={}
    with ThreadPoolExecutor(3) as ex:
        for k,x in ex.map(one,range(n)):
            w=x.split()[0]; cnt[w]=cnt.get(w,0)+1
            if w not in('ok','stop') and cnt[w]<=6: print(k,x,flush=True)
    print(cnt)
