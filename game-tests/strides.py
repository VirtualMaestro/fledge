"""strides.py FLEDGE FIRST COUNT: random loops over arrays with indexes such as a[c-i], a[i*k+c], a[n-1-2*i], also near the ends of int, in a
struct, a row of a list or the same array: build (all checks) and build --release (loops without checks) must say the same, errors included."""
import sys,os,random,subprocess,tempfile,shutil,json
NF,NA=40,40
def index(r,depth=0):
    """an expression with i"""
    k=r.random()
    if depth>2 or k<.18: return 'i'
    c=lambda:r.choice(('n','c','d',str(r.randrange(0,5)),str(r.randrange(0,5)),'(n-1)','(c+d)','(c*2)','(n-c)','len(a)','(len(a)-1)','2147483647','-c','(d-2147483647)','c*d') if r.random()<.9 else ('q','(q-1)','long(c)'))
    if k<.40: return f'{c()}-{par(index(r,depth+1))}'
    if k<.58: return f'{par(index(r,depth+1))}{r.choice("+-")}{par(c())}'
    if k<.68: return f'{c()}+{par(index(r,depth+1))}'
    if k<.95: return r.choice((f'{par(index(r,depth+1))}*{r.choice((1,2,3,4,7,16,100,255,256,300))}',f'{r.choice((2,3,5,250))}*{par(index(r,depth+1))}'))
    return f'-{par(index(r,depth+1))}'
def par(s): return s if s.isalnum() or s[0]=='(' and s.count('(')==1 and s[-1]==')' or s.startswith('len(a)') and len(s)==6 else f'({s})'
def func(r,j):
    pre=[]; arr=['a','b','w.p','w.o','g[1]','g[c&1]','a']
    A=lambda:r.choice(arr); I=lambda:index(r)
    def val():
        k=r.random()
        if k<.5: return f'{A()}[{I()}]'
        if k<.7: return f'({A()}[{I()}]^{A()}[{I()}])'
        if k<.8: return f'({A()}[{I()}]&255)*3'
        return r.choice(('i&127','i^c','7','(n^i)&1023'))
    body=[]
    for _ in range(r.choice((1,1,1,2,2,3))):
        k=r.random()
        if k<.35: body.append(f't ^= {val()}')
        elif k<.45: body.append(f'if {val()}>{r.randrange(200)} {{ t ^= {val()} }}')
        elif k<.52: body.append(f'if i>{r.randrange(4)} {{ {A()}[{I()}] = i&63 }}')
        elif k<.6: body.append(f's[{I()}] = {val()}&255')
        elif k<.68: body.append(f'x[{I()}] = f32({val()}&255)')
        elif k<.74: body.append(f'l[{I()}] = {val()}')
        else: body.append(f'{A()}[{I()}] {r.choice(("=","=","^="))} {val()}')
    if r.random()<.2: body.insert(r.randrange(len(body)+1),f'let m = {r.choice(("c-i","n-1-i","i*3","i+c"))}'); body.append(f'{A()}[m] = 5')
    if r.random()<.72: loop=f'for i in {r.choice(("0","0","0","c","1","d","(n+1)/2","c+1"))}..{r.choice(("n","n","n","len(a)","n-1","d","n/2"))} {{\n'
    else: loop=f'var i = {r.choice(("0","0","c","1"))}\n\twhile i{r.choice(("<","<="))}{r.choice(("n","n","d"))} {{\n'; body.append(f'i += {r.choice(("1","2","3","z","z"))}'); body=[b for b in body if 'let m' not in b and '[m]' not in b]
    return f'fn e{j}(a: [int], b: [int], s: [u8], x: [f32], l: [long], w: W, g: [[int]], n, c, d, z: int, q: long) -> int {{\n\tvar t = 0\n\t{loop}'+''.join(f'\t\t{b}\n' for b in body)+'\t}\n\treturn t\n}\n'
def main():
    fl,first,count=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); bad=quick=0; seen={}
    for s in range(first,first+count):
        r=random.Random(s); d=tempfile.mkdtemp(); fs=[func(r,j) for j in range(NF)]
        def put(fs):
            open(d+'/m.fdg','w').write('struct W {\n\tp, o: [int]\n}\n\n'+'\n'.join(fs)+'''
fn made(n, k: int) -> [int] {
	let a: [int] = array(n, 0)
	for i in 0..n { a[i] = i*k&1023 }
	return a
}

fn main() {
	let v = map(args(), x => int(x))
	let a = made(v[1], 37)
	let b = v[7]==1 ? a : made(v[2], 91)
	let s: [u8] = array(v[1], 0)
	let x: [f32] = array(v[2], 0.0)
	let l: [long] = array(v[1], 0)
	let w = W { p: v[7]==2 ? a : made(v[1], 11), o: made(v[2], 13) }
	let g = [made(v[1], 5), made(v[2], 7)]
	let q = long(v[4])
	var t = 0
	match v[0] {
'''+''.join(f'\t\t{f.split("(")[0][4:]} => t = {f.split("(")[0][3:]}(a, b, s, x, l, w, g, v[3], v[4], v[5], v[6], q)\n' for f in fs)+'''		_ => print("no")
	}
	var h: long = t
	for y in [a, b, w.p, w.o, g[0], g[1]] {
		for u in y { h = h*31+u }
	}
	for u in s { h = h*31+u }
	for u in x { h = h*31+int(u) }
	for u in l { h = h*31+u }
	print(h)
}
''')
        for _ in range(12):
            put(fs); c=json.loads(subprocess.run([fl,'check',d+'/m.fdg'],capture_output=True,text=True).stdout)
            if c.get('ok'): break
            src=open(d+'/m.fdg').read().split('\n'); out=set()
            for e in c['errors']:
                for L in [int(e['at'].split(':')[0])]+[x for x in e.get('more_lines',[])]:
                    j=next((src[i] for i in range(L-1,-1,-1) if src[i].startswith('fn ')),''); out.add(j.split('(')[0]); seen[e['message'][:60]]=seen.get(e['message'][:60],0)+1
            fs=[f for f in fs if f.split('(')[0] not in out]
        else: print('no program',s,c['errors'][:1]); continue
        for o,m in(('slow',[]),('fast',['--release','--emit-c',d+'/m.c'])):
            p=subprocess.run([fl,'build',*m,d+'/m.fdg','-o',f'{d}/{o}'],capture_output=True,text=True)
            if p.returncode: print('BUILD',s,o,p.stdout[-300:],p.stderr[-300:])
        ran=ok=0; quick+=open(d+'/m.c').read().count('tn_fits(')-1 if os.path.exists(d+'/m.c') else 0
        for f in fs:
            j=f.split('(')[0][4:]
            for _ in range(NA):
                L,K=r.choice((0,1,5,17,64,300)),r.choice((1,17,64,300)); M=2147483647; near=lambda:r.choice((M,M-1,-M,-M-1,M-r.randrange(300),-M+r.randrange(300),M//2,M//3,M//255))
                n=r.choice((L,L,L//2,L//3,L-1,r.randrange(-2,40))); c=r.choice((0,1,L-1,L,L-1,n,-1,r.randrange(-5,60),L//2,near())) ; e=r.choice((0,1,2,L-1,r.randrange(-5,60),near())); z=r.choice((1,1,2,3,7,M,M-5,-1)) 
                if r.random()<.12: n=near()
                a=[j,L,K,n,c,e,z,r.choice((0,0,1,2))]
                def runs(limit):
                    R=[]
                    for o in('slow','fast'):
                        try: p=subprocess.run([f'{d}/{o}',*map(str,a)],capture_output=True,text=True,timeout=limit); R.append((p.returncode,p.stdout,p.stderr))
                        except subprocess.TimeoutExpired: R.append('time')
                    return R
                R=runs(.4)
                if R[0]!=R[1] and 'time' in R: R=runs(20)
                ran+=1; ok+=R[0]!='time' and R[0][0]==0
                if R[0]!=R[1]: bad+=1; print('DIFFERENT seed',s,'args',a,'\n',f,R) if bad<4 else 0
        if os.environ.get('SHOW'): print(s,len(fs),'functions',ran,'runs',ok,'to the end')
        shutil.rmtree(d)
    print(count,'programs,',quick,'loops without checks,',bad,'different',sorted(seen.items(),key=lambda x:-x[1])[:5])
main()
