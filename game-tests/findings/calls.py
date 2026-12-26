"""Bytes a round that a loop keeps when a store stands in it or in a function that it calls, alone and with a text of the round.
Usage: python3 calls.py FLEDGE   in a folder that also has `peak` (peak.c); writes its programs there. About 10 s."""
import os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
F=sys.argv[1]
PRE='''struct Item { id: int, name: str }
struct W { a: [Item], b: [Item], one: Item, two: Item, n: int }
fn item(i: int) -> Item = Item { id: i, name: "n"+str(i) }
'''
# name: (functions, call in the loop)
C={
'nothing':('fn act(w: W, f: int) { w.n = f }','act(w, f)'),
'literal':('fn act(w: W, f: int) { w.one = Item { id: f, name: "x" } }','act(w, f)'),
'param, old':('fn act(w: W, x: Item) { w.one = x }','act(w, w.a[f%4])'),
'param, new':('fn act(w: W, x: Item) { w.one = x }','act(w, item(f))'),
'push param, new':('fn act(w: W, x: Item) {\n\tpush(w.a, x)\n\tif len(w.a)>8 { remove(w.a, 0) }\n}','act(w, item(f))'),
'field':('fn act(w: W, f: int) { w.one = w.a[f%4] }','act(w, f)'),
'field same type swap':('fn act(w: W) {\n\tlet t = w.one\n\tw.one = w.two\n\tw.two = t\n}','act(w)'),
'move':('fn act(w: W) {\n\tpush(w.b, remove(w.a, 0))\n\tpush(w.a, remove(w.b, 0))\n}','act(w)'),
'move with let':('fn act(w: W) {\n\tlet x = remove(w.a, 0)\n\tpush(w.a, x)\n}','act(w)'),
'let then change':('fn act(w: W, f: int) {\n\tlet x = item(f)\n\tif f%2==0 { x.id = 3 }\n\tw.one = x\n}','act(w, f)'),
'let in if':('fn act(w: W, f: int) {\n\tif f>=0 {\n\t\tlet x = item(f)\n\t\tw.one = x\n\t}\n}','act(w, f)'),
'setter in setter':('fn put(w: W, x: Item) { w.one = x }\nfn act(w: W, f: int) { put(w, item(f)) }','act(w, f)'),
}
T='\t\ttotal += len("text "+str(f+1000000)+" of a frame of the game")\n'
def src(c,form,text):
    fn,call=C[c]
    body='\t\t'+call+'\n'
    if form=='loop':
        b=fn[fn.rindex('fn act'):]; b=b[b.index('{')+1:b.rindex('}')].strip('\n')
        x=call[call.index('(')+1:-1].split(', ',1); 
        if 'x: Item' in fn[fn.rindex('fn act'):].split('{')[0]: b='\tlet x = '+x[1]+'\n'+('\t'+b.strip() if '\n' not in b else b)
        body=''.join('\t'+('\t' if '\n' not in b and not l.startswith('\t') else '')+l+'\n' for l in b.split('\n'))
    return PRE+(fn if form=='fn' else fn[:fn.rindex('fn act')])+'\nfn main() {\n\tlet w = W { a: map(range(0, 4), i => item(i)), b: [], one: item(1), two: item(2), n: 0 }\n\tvar total: long = 0\n\tfor f in 0..int(args()[0]) {\n'+body+(T if text else '')+'\t}\n\tprint(total+w.one.id)\n}\n'
def run(j):
    c,form,text=j; n=f"{list(C).index(c)}_{form}_{int(text)}_{os.path.basename(F.split('/target')[0])}"
    open(n+'.fdg','w').write(src(*j))
    r=subprocess.run([F,'build','--release',n+'.fdg','-o',n],capture_output=True,text=True)
    if r.returncode: return j,(r.stdout+r.stderr)[:300]
    v=[]
    for k in(200000,1200000):
        e=dict(os.environ,PEAK=n+'.pk'); p=subprocess.run(['./peak','./'+n,str(k)],env=e,capture_output=True)
        if p.returncode: return j,'exit '+str(p.returncode)
        v.append(int(open(n+'.pk').read())*1024)
    return j,round((v[1]-v[0])/1e6)
J=[(c,f,t) for c in C for f in('loop','fn') for t in(False,True)]
R=dict(ThreadPoolExecutor(4).map(run,J))
print(f"{'':22} loop  +text    fn  +text   bytes a round")
for c in C: print(f"{c:22}",*(f"{R[c,f,t]:>5}" for f in('loop','fn') for t in(False,True)))
