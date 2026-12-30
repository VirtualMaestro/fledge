# random programs of numbers of every size in CPU code; with and without a vec2 they must print the same
import random,subprocess,sys,os,tempfile,concurrent.futures as cf
C=sys.argv[1]
def prog(r):
    F=[('a','u32'),('b','u8'),('c','i16'),('d','int'),('e','long'),('f','u16'),('g','f32'),('h','i8')]
    out=['struct P { '+', '.join(f'{n}: {t}' for n,t in F)+', xs: [u32], ys: [u8], ls: [long], m: {str: u32}, o: long? }','enum E {\n\tNum(u32)\n\tTwo(u16, u32)\n\tNo\n}']
    vars=[]
    def num(d,vs):
        c=r.random()
        if d>2 or c<.45: return r.choice(vs+['p.a','p.b','p.c','p.d','p.e','p.f','p.xs[1]','p.ys[0]','p.ls[0]','p.m["k"]','len(p.xs)',str(r.choice([1,2,3,7,100,65535])),'(p.o ?? 5)','sum(p.xs)','id(p.a)'])
        if c<.85: return f'({num(d+1,vs)}{r.choice("+-*+-")}{num(d+1,vs)})'
        if c<.9: return f'min({num(d+1,vs)}, {num(d+1,vs)})' if 0 else f'({num(d+1,vs)}%97)'
        if c<.95: return f'(-{num(d+1,vs)})'
        return f'({num(d+1,vs)}/3)'
    k=[0]
    def block(d,vs):
        o=[]
        vs=list(vs)
        for _ in range(r.randint(1,4)):
            k[0]+=1; n=f'v{k[0]}'; c=r.random()
            if c<.2: o.append(f'let {n} = {num(0,vs)}'); vs.append(n)
            elif c<.3: o.append(f'var {n}: long = {num(0,vs)}'); o.append(f'{n} += {num(1,vs)}'); vs.append(n)
            elif c<.5 and d<3: o+= [f'for {n} in {r.choice(["p.xs","p.ys","p.ls","p.xs[1..]"])} {{']+block(d+1,vs+[n])+['}']
            elif c<.6: o.append(f'show(sum(p.xs, {n} => {num(1,vs+[n])}))')
            elif c<.65: o.append(f'show(map(p.xs, {n} => {num(1,vs+[n])})[0])')
            elif c<.7: o.append(f'if let {n} = p.o {{ show({num(1,vs+[n])}) }}')
            elif c<.76: o.append(f'match e {{\nNum({n}) => show({num(1,vs+[n])})\nTwo({n}, w{n}) => show({num(1,vs+[n,"w"+n])})\nNo => show(1)\n}}')
            elif c<.8: o.append(f'show(count(p.xs, {n} => {num(1,vs+[n])}>{num(1,vs+[n])}))')
            else: o.append(f'show({num(0,vs)})')
        return o
    body='\n'.join(block(0,vars))
    out.append('fn show(x: long) { print(x) }\nfn id(x: long) -> long = x\n')
    out.append(f'fn main() {{\nlet p = P {{ a: 4000000000, b: 200, c: -300, d: 70000, e: 5, f: 60000, g: 1.5, h: -100, xs: [4294967295, 3000000000, 1], ys: [255, 3], ls: [7, 8], m: {{"k": 4100000000}}, o: 4200000000 }}\nlet e = {r.choice(["Num(4000000001)","Two(65535, 4000000002)"])}\n{body}\nprint(p.a)\n}}\n')
    return '\n'.join(out)
def one(s):
    t=prog(random.Random(s)); res=[]
    with tempfile.TemporaryDirectory() as d:
        for add in ('','\nfn zz() -> vec2 { return vec2(1.0) }\n'):
            open(d+'/x.fdg','w').write(t+add)
            for m in (['run'],['run','--interpret']):
                p=subprocess.run([C,*m,'x.fdg'],cwd=d,capture_output=True,text=True,timeout=60); res.append((p.returncode,p.stdout[:3000],p.stderr[:300]))
    k='ok' if res[0][0]==0 else 'refused' if '"errors"' in res[0][1] else 'stops'
    return s,k if all(x==res[0] for x in res) else 'DIFFERENT',res
n={}
with cf.ThreadPoolExecutor(3) as x:
    for s,k,res in x.map(one,range(int(sys.argv[2]),int(sys.argv[3]))):
        n[k]=n.get(k,0)+1
        if k=='DIFFERENT' or k=='refused':
            if n[k]<4: print(s,k,[(q[1][-200:] if q[0]==0 or "errors" not in q[1] else q[1][60:330])+q[2] for q in res][::2])
print(n)
