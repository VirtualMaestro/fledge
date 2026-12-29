# random compute shaders: the CPU (fledge run) against SPIR-V on lavapipe
# shader_fuzz.py COMPILER SEED N; needs vkrun next to it (cc vkrun.c -o vkrun -lvulkan), lavapipe, glslangValidator
import json as json_, random,subprocess,sys,os,struct,math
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
        for e in ['.hlsl','.hlsl50','.glsl','.wgsl','.msl','.cpp','.out','.spv','.spirv.spv','.hlsl.spv','.hlsl50.spv','.glsl.spv','.wgsl.spv','.xs','.fs','.io','.fo']+([] if keep else ['.fdg']):
            if os.path.exists(b+e): os.remove(b+e)
        return k,x
    c,o,e=sh(F,'run',p)
    if c==1 or 'errors' in o[:40]: return end('CHECK '+o[:400])
    if c: return end('stop' if os.environ.get('MATRIX') else 'stop',False) if 'FDG1' in e+o else end(f'RUN {c} {(o+e)[:300]}')
    want=list(map(int,o.split()))
    if os.environ.get('PACK'): # for a machine with another GPU: gpu_pack.py runs it
        P=os.environ['PACK']; os.makedirs(P,exist_ok=True)
        for tg in os.environ.get('TARGETS','msl').split(','):
            c,o,e=sh(F,'shader',p,'--target',tg,'-o',f'{P}/{seed}_{k}.{tg}')
            if c: return end(tg.upper()+'GEN '+(o+e)[:400])
        with open(f'{P}/{seed}_{k}.json','w') as j: json_.dump({'name':MX[k][0] if os.environ.get('MATRIX') else f'random {seed} {k}','xs':xs,'fs':fs,'n':N,'inv':INV,'want':want},j)
        return end('ok',False)
    c,o,e=sh(F,'shader',p,'--target','spirv','-o',b+'.spv')
    if c: return end('SHADER '+(o+e)[:400])
    c,o,e=sh('spirv-val',b+'.spv')
    if c: return end('VAL '+(o+e)[:400])
    A=os.environ.get('NAGA','naga'); ran=0
    H5=['--sib','0','--stb','0','--suavb','2']
    for tg in os.environ.get('TARGETS','spirv,hlsl,hlsl50,glsl,wgsl').split(','):
        spv=b+'.'+tg+'.spv'
        if tg=='spirv': os.replace(b+'.spv',spv)
        else:
            c,o,e=sh(F,'shader',p,'--target',tg,'-o',b+'.'+tg)
            if c: return end(tg.upper()+'GEN '+(o+e)[:400])
            cmd={'hlsl':['glslangValidator','-D','-S','comp','-e','go','-V','--target-env','vulkan1.1','-o',spv],'hlsl50':['glslangValidator','-D','-S','comp','-e','go','-V','--target-env','vulkan1.1','-o',spv],'glsl':['glslangValidator','-S','comp','-V','--target-env','vulkan1.1','-o',spv],'wgsl':[A],'msl':['clang++','-std=c++20','-O1',*(['-DISIGN'] if os.environ.get('ISIGN') else []),'-fwrapv','-ffp-contract=off','-w','-I'+H+'/shim','-o',b+'.out']}[tg]
            if tg=='msl': t=open(b+'.msl').read(); open(b+'.cpp','w').write(t+'\n#include "host.inc"\n')
            if tg=='hlsl50':
                t=open(b+'.hlsl50').read(); import re; num={'xs':0,'fs':1,'iout':2,'fout':3}
                open(b+'.hlsl50','w').write(re.sub(r'(go_(\w+) : register\([tu])\d\)',lambda q:f'{q[1]}{num[q[2]]})',t))
            c,o,e=sh(*cmd,b+('.cpp' if tg=='msl' else '.'+tg),*([spv] if tg=='wgsl' else []))
            if c: return end(tg.upper()+' '+(o+e)[:600])
        x=compare(b,spv,'main' if tg=='glsl' else 'go',xs,fs,want,N)
        if x: return end(tg+x)
    return end('ok',False)
def compare(b,spv,entry,xs,fs,want,N):
    open(b+'.xs','wb').write(struct.pack('16i',*xs)); open(b+'.fs','wb').write(struct.pack('16f',*fs)); open(b+'.io','wb').write(bytes(4*INV*N)); open(b+'.fo','wb').write(bytes(4*INV*N))
    c,o,e=sh(b+'.out',str(INV),*[f'{b}.{x}' for x in('xs','fs','io','fo')]) if spv.endswith('.msl.spv') else sh(H+'/vkrun',spv,entry,str(INV),*[f's:{b}.{x}' for x in('xs','fs','io','fo')])
    if c: return (f'VK {c} {(o+e)[:300]}')
    got=list(struct.unpack(f'{INV*N}i',open(b+'.io','rb').read())+struct.unpack(f'{INV*N}i',open(b+'.fo','rb').read()))
    d=[]
    f=lambda x: struct.unpack('f',struct.pack('i',x))[0]
    for i,(a,g) in enumerate(zip(want,got)):
        if a!=g:
            if i>=INV*N:
                x,y=f(a),f(g)
                if x==y or (x!=x and y!=y) or abs(x-y)<=(1e-3 if os.environ.get('MATRIX') else 1e-4)*max(1,abs(x)): continue
                d.append(f'f[{(i-INV*N)//N}][{i%N}] cpu {x} gpu {y}')
            else: d.append(f'i[{i//N}][{i%N}] cpu {a} gpu {g}')
    return f'DIFF {len(d)}: '+'; '.join(d[:3]) if d else ''

# every function and operator with every type, one small shader each: MATRIX=1
def matrix():
    out=[]; W=lambda k,n:({'f':'float','i':'int','u':'u32'} if n==1 else {'f':f'vec{n}','i':f'ivec{n}','u':f'uvec{n}'})[k]
    def add(name,k,n,ex,rk,rn,lets): out.append((f'{name} {W(k,n)}',ex,rk,rn,lets))
    def val(k,n,at,how):
        def one(j):
            q=(at*3+j)%16
            if k=='i': return f'xs[(i+{q})&15]'
            if k=='u': return f'bitcast_u32(xs[(i+{q})&15])'
            x=f'fs[(i+{q})&15]'
            return {'any':x,'unit':f'(clamp({x}, -7.5, 7.5)*0.125)','pos':f'(abs({x})+0.125)','small':f'({x}*0.25)'}[how]
        return one(0) if n==1 else f'{W(k,n)}({", ".join(one(j) for j in range(n))})'
    def lit(k,n,at,how):
        def one(j):
            q=(at*5+j*3)
            if k=='i': return str([-7,3,0,1000,-2147483648+1,5][q%6])
            if k=='u': return f'u32({[7,3,0,4294967295,2147483648,5][q%6]})'
            return {'any':['-1.5','2.25','0.0','7.0','-0.5'],'unit':['-0.5','0.25','0.0','0.75','-0.875'],'pos':['1.5','2.25','0.125','7.0','3.5'],'small':['-0.5','0.25','0.0','1.75','-0.875']}[how][q%5]
        return one(0) if n==1 else f'{W(k,n)}({", ".join(one(j) for j in range(n))})'
    fl=dict(sin='any',cos='any',tan='unit',asin='unit',acos='unit',atan='any',sinh='small',cosh='small',tanh='any',exp='small',exp2='small',log='pos',log2='pos',sqrt='pos',inversesqrt='pos',floor='any',ceil='any',fract='any',trunc='any',radians='any',degrees='any',saturate='any')
    for V in (val,lit):
        z='' if V is val else ' literal'
        for n in (1,2,3,4):
            for f,h in fl.items(): add(f+z,'f',n,f'{f}(a)','f',n,[V('f',n,0,h)])
            for f,h1,h2 in (('pow','pos','small'),('atan2','pos','any'),('step','any','any')): add(f+z,'f',n,f'{f}(a, b)','f',n,[V('f',n,0,h1),V('f',n,1,h2)])
            add('mix'+z,'f',n,'mix(a, b, c)','f',n,[V('f',n,j,'any') for j in range(3)]); add('fma'+z,'f',n,'fma(a, b, c)','f',n,[V('f',n,j,'any') for j in range(3)])
            add('smoothstep'+z,'f',n,'smoothstep(a, a+2.0, c)','f',n,[V('f',n,0,'any'),V('f',n,1,'any'),V('f',n,2,'any')])
            for k in 'fiu':
                for f in ('abs','sign'): add(f+z,k,n,f'{f}(a)',k,n,[V(k,n,0,'any')])
                for f in ('min','max'): add(f+z,k,n,f'{f}(a, b)',k,n,[V(k,n,0,'any'),V(k,n,1,'any')])
                add('clamp'+z,k,n,'clamp(a, min(b, c), max(b, c))',k,n,[V(k,n,j,'any') for j in range(3)])
                add('select'+z,k,n,'select(a, b, xs[i&15]>0)',k,n,[V(k,n,j,'any') for j in range(2)])
                if n>1:
                    s='2.0' if k=='f' else '3' if k=='i' else 'u32(3)'
                    add('min scalar'+z,k,n,f'min(a, {s})',k,n,[V(k,n,0,'any')]); add('clamp scalar'+z,k,n,f'clamp(a, {s}, {s}+{s})',k,n,[V(k,n,0,'any')])
                for op in ('+','-','*','/','%'):
                    if k=='f' and op=='%': continue
                    d={'f':'pos','i':'any','u':'any'}[k]; b=V(k,n,1,d)
                    if k!='f' and op in '/%': b=(lambda t:f'max({t}, {W(k,n)}({"1" if k=="i" else "u32(1)"}))' if n>1 else f'max({t}, {"1" if k=="i" else "u32(1)"})')(f'abs({b})' if k=='i' else b)
                    if k!='f' and op=='*' or k=='i': a_=f'({V(k,n,0,"any")}%{"32749" if k=="i" else "u32(65521)"})' if n==1 else f'({V(k,n,0,"any")}%{W(k,n)}({"32749" if k=="i" else "u32(65521)"}))'; b=b if op in '/%' else a_
                    else: a_=V(k,n,0,'any')
                    if k=='u' and op=='-': a_,b=f'max({V(k,n,0,"any")}, {V(k,n,1,"any")})',f'min({V(k,n,0,"any")}, {V(k,n,1,"any")})'
                    if k=='u' and op=='+': a_,b=a_.replace(a_,f'({V(k,n,0,"any")}/{W(k,n)}(u32(2)))' if n>1 else f'({V(k,n,0,"any")}/u32(2))'),(f'({V(k,n,1,"any")}/{W(k,n)}(u32(2)))' if n>1 else f'({V(k,n,1,"any")}/u32(2))')
                    add('op'+op+z,k,n,f'a{op}b',k,n,[a_,b])
                for k2 in 'fiu':
                    if k==k2 and n==1: continue
                    src=V(k,n,0,'any')
                    if k2=='u' and k!='u': src=f'abs({src}%{W(k,n)}(32749))' if k=='i' and n>1 else f'abs({src}%32749)' if k=='i' else f'abs({src})'
                    if k2=='i' and k=='u': src=f'min({src}, {W(k,n)}(u32(2147483647)))' if n>1 else f'min({src}, u32(2147483647))'
                    add('to '+W(k2,n)+z,k,n,f'{W(k2,n)}(a)',k2,n,[src])
            for k in 'iu':
                if n>1: continue
                for op in ('&','|','^'): add('op'+op+z,k,n,f'a{op}b',k,n,[V(k,n,0,'any'),V(k,n,1,'any')])
                for q in (0,1,7,31): add(f'>>{q}{z}',k,n,f'a>>{q}',k,n,[V(k,n,0,'any')])
                add('>>n'+z,k,n,'a>>(xs[i&15]&31)',k,n,[V(k,n,0,'any')]); add('<<n'+z,k,n,f'(a&{"1" if k=="i" else "u32(1)"})<<(xs[i&15]&{30 if k=="i" else 31})',k,n,[V(k,n,0,'any')])
                for f in ('count_ones','count_leading_zeros','count_trailing_zeros','reverse_bits','~','-'):
                    if f=='-' and k=='u': continue
                    add(f+z,k,n,f'{f}(a)' if len(f)>1 else f'{f}a',k,n,[V(k,n,0,'any')])
            for k in 'fiu':
                if n==1:
                    for op in ('<','<=','>','>=','==','!='): add('op'+op+z,k,n,f'int(a{op}b)','i',1,[V(k,n,0,'any'),V(k,n,1,'any')])
            if n>1:
                a,b,c=(V('f',n,j,'any') for j in range(3))
                add('dot'+z,'f',n,'dot(a, b)','f',1,[a,b]); add('length'+z,'f',n,'length(a)','f',1,[V('f',n,0,'pos')]); add('distance'+z,'f',n,'distance(a, b)','f',1,[a,V('f',n,1,'pos')])
                add('normalize'+z,'f',n,'normalize(a)','f',n,[V('f',n,0,'pos')]); add('reflect'+z,'f',n,'reflect(a, normalize(b))','f',n,[a,V('f',n,1,'pos')]); add('refract'+z,'f',n,'refract(normalize(a), normalize(b), 0.75)','f',n,[V('f',n,0,'pos'),V('f',n,1,'pos')]); add('faceforward'+z,'f',n,'faceforward(a, b, c)','f',n,[a,b,c])
                if n==3: add('cross'+z,'f',n,'cross(a, b)','f',n,[a,b])
                for i,m in enumerate(('m*a','a*m','(m*m)*a','transpose(m)*a','m*a+m[1]')): add(f'mat{n} {m}'+z,'f',n,m,'f',n,[a])
                add(f'determinant{z}','f',n,'determinant(m)*a.x','f',1,[a])
            else:
                add('length'+z,'f',1,'length(a)','f',1,[V('f',1,0,'any')]) ; add('distance'+z,'f',1,'distance(a, b)','f',1,[V('f',1,0,'any'),V('f',1,1,'any')])
    # writes through an index: lanes, columns, lanes of columns, in a variable, a struct and an array
    x,y,z='xs[(i+1)&15]','(i%3)','fs[(i+5)&15]'
    def wr(name,k,n,var,lines,ex): out.append((f'write {name} {n}',ex,k,n,['RAW']+[var]+lines))
    for n in (2,3,4):
        I=f'({x}&{1 if n==2 else 3})%{n}'; J=f'(i%{n})'; v=f'vec{n}'; m=f'mat{n}'
        for op in ('=','+=','*='):
            for k,t,e in (('f',v,z),('i','i'+v,'(xs[(i+5)&15]&255)'),('u','u'+v,'bitcast_u32(xs[(i+5)&15]&255)')):
                o={'f':'1.5','i':'3','u':'u32(3)'}[k]
                wr(f'{t} {op}',k,n,f'var a = {t}({o})',[f'a[{I}] {op} {e}'],'a')
                wr(f'array {t} {op}',k,n,f'var b = array(3, {t}({o}))',[f'b[{y}][{I}] {op} {e}'],f'b[0]+b[1]+b[2]')
            wr(f'{m} col {op}','f',n,f'var a = {m}(1.5)',[f'a[{I}] {op} {v}({z})'],f'a*{v}(1.0)')if op!='*=' else None
            wr(f'{m} lane {op}','f',n,f'var a = {m}(1.5)',[f'a[{I}].y {op} {z}'],f'a[0]+a[1]*2.0+a[{n-1}]*3.0')
            wr(f'{m} lanes {op}','f',n,f'var a = {m}(1.5)',[f'a[{I}].yx {op} vec2({z}, 2.0)'],f'a[0]+a[1]*2.0+a[{n-1}]*3.0')
            wr(f'{m} both {op}','f',n,f'var a = {m}(1.5)',[f'a[{I}][{J}] {op} {z}'],f'a[0]+a[1]*2.0+a[{n-1}]*3.0')
            wr(f'{m} right {op}','f',n,f'var a = {m}(1.5)',[f'a[1][{J}] {op} {z}'],f'a[0]+a[1]*2.0+a[{n-1}]*3.0')
            wr(f'array {m} {op}','f',n,f'var a = array(3, {m}(1.5))',[f'a[{y}][{I}][{J}] {op} {z}'],f'a[0][0]+a[1][1]*2.0+a[2][{n-1}]*3.0+a[1][0]')
            wr(f'loop {op}','f',n,f'var a = {v}(1.5)',[f'for k in 0..{n} {{ a[k] {op} fs[(i+k)&15] }}'],'a')
            wr(f'loop to {op}','f',n,f'var a = {v}(1.5)',[f'for k in 0..{I} {{ a[k] {op} fs[(i+k)&15] }}'],'a')
    return out
MX=matrix()
def gen_matrix(k):
    name,ex,rk,rn,lets=MX[k]; N=16; n=int(name[-1]) if name[-1] in '234' and 'u32' not in name[-4:] else 1
    raw=lets[0]=='RAW'; n=rn if raw else n
    b=['	let i = int(id.x)']+(['	'+x for x in lets[1:]] if raw else [f'	let {"abc"[j]} = {x}' for j,x in enumerate(lets)])
    if name.startswith(('mat','determinant')): b.append(f'	let m = mat{n}({", ".join(f"vec{n}("+", ".join(f"fs[{(q*n+j)%16}]*0.25" for j in range(n))+")" for q in range(n))})')
    b.append(f'	let r = {ex}'); c=lambda j:'r' if rn==1 else 'r.'+'xyzw'[j]
    for j in range(rn): b.append(f'	{"fout" if rk=="f" else "iout"}[i*{N}+{j}] = {"bitcast_int("+c(j)+")" if rk=="u" else c(j)}')
    xs=[0,1,-1,7,2147483647,-2147483648+1,1000,-255,12345,-9999,31,64,-7,2,65536,-65536]; fs=[0.0,0.5,-0.5,1.0,-1.0,2.25,-3.75,8.0,-8.0,0.125,1.5,-1.5,6.5,-2.0,3.0,0.0]
    src='@compute(1)\nfn go(@builtin(global_invocation_id) id: uvec3, xs: [int], fs: [float], iout: [int], fout: [float]) {\n'+'\n'.join(b)+f'''
}}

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
if os.environ.get('MATRIX'): gen=gen_matrix; n=min(n,len(MX)) if n else len(MX)
if __name__=='__main__':
    if len(sys.argv)>4: print(gen(int(sys.argv[4]))[0]); sys.exit()
    cnt={}
    with ThreadPoolExecutor(3) as ex:
        for k,x in ex.map(one,range(n)):
            w=x.split()[0]; cnt[w]=cnt.get(w,0)+1; x=(MX[k][0]+': '+x) if os.environ.get('MATRIX') else x
            if w not in('ok','stop') and cnt[w]<=(400 if os.environ.get('MATRIX') else 6): print(k,x,flush=True)
    print(cnt)
