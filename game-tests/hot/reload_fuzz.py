#!/usr/bin/env python3
"""reload_fuzz.py HOST FIRST COUNT: random programs whose functions are replaced while their loops run (fledge_reload).
What an accepted reload gives must be what one program with all versions gives, which picks the version by number."""
import random,sys,os,re,subprocess,tempfile,shutil,collections,concurrent.futures as cf
import gen_rounds
here=os.path.dirname(os.path.abspath(__file__))
src=open(here+'/../tools/callee_fuzz.py').read().split('\nprint(P)')[0].replace('sys.argv','ARGV')
FREE=['all.cur = node(i)','all.leaf = all.cur.sub','all.rows[i%3] = all.cur.a','push(all.cur.a, i)','push(all.other.a, len(all.cur.a))','hold(all, all.list[1])',
 'all.other = same(all.cur)','all.list[i%3].sub = leaf(i)','all.list[i%3] = all.other','all.cur.kids[0] = all.leaf','all.leaf = leaf(i)','all.fns[i%2] = () => i+all.cur.n',
 'all.names[i%2] = "q"+str(i)','all.names[0] = all.cur.name','all.m["k1"] = all.cur','all.m["k1"] = node(i)','s += 5','all.cur = Node { n: i, name: all.other.name, a: all.rows[0], sub: all.leaf, kids: [all.leaves[0], leaf(i)] }',
 'all.leaves[i%2] = all.leaf','all.rows[1] = [i, 2, 3, 4, 5]','reverse(all.cur.a)','let zz = all.cur\n	all.cur = node(i+1)\n	s += total(zz)','all.cur.name = "z"+str(i)','all.leaf.xs = all.rows[2]']
HELP={'same':['return x','return node(x.n)','x.name = "s"+str(x.n)\n	return x','return Node { n: x.n, name: x.name, a: x.a, sub: x.sub, kids: x.kids }','push(x.a, 1)\n	return x','if x.n%2 == 0 {\n		return node(3)\n	}\n	return x'],
 'hold':['all.other = x\n	return 1','all.other = node(x.n)\n	return 1','return 1','all.other = x\n	all.cur = x\n	return 1','all.other = same(x)\n	return 1','push(all.list, x)\n	remove(all.list, 0)\n	return 1','all.fns[0] = () => x.n\n	return 1'],
 'hold_leaf':['all.leaf = x\n	return 0','all.leaf = leaf(x.n)\n	return 0','return 0','all.cur.sub = x\n	return 0','all.leaves[0] = x\n	return 0'],
 'hold_row':['all.rows[0] = x\n	return 2','all.rows[0] = [x[0], x[1], x[0], 9]\n	return 2','return 2','all.cur.a = x\n	return 2','all.leaf.xs = x\n	return 0'],
 'leaf':['return Leaf { n: i, xs: [i, i+1, i+2, i+3, i+4], t: "leaf"+str(i) }','return Leaf { n: i+1, xs: [i, i+1, i+2, i+3, i+4, 5], t: "le" }']}
def split(text): h,b=text.split('{\n',1); return h+'{\n',b.rstrip()[:-1].rstrip('\n')
def program(seed):
    r=random.Random(seed); zz=[0]
    def free():
        zz[0]+=1; return '	'+r.choice(FREE).replace('zz',f'z{zz[0]}')
    g={'__name__':'g','ARGV':['x',str(seed),'3']}; exec(src,g)
    P=g['P']; N=r.randrange(1,4); F={}
    for m in re.finditer(r'^fn (\w+)\(.*?^}\n',P,re.S|re.M): F[m[1]]=split(m[0])
    types=P[:P.index('fn leaf(')]
    for k in range(N): F[f'f{k}']=split(g['body'](k))
    base={k:b for k,(h,b) in F.items()}
    V=[dict(base)]; edit=[f'f{k}' for k in range(N)]
    def change(cur):
        k=r.choice(edit*3+list(HELP)); d=dict(cur)
        if k in HELP: d[k]='	'+r.choice(HELP[k]); return d
        # statements at the first level, in one piece
        st=re.split(r'\n(?=\t[^\t}])',d[k]); x=r.randrange(5); i=r.randrange(1,len(st))
        if x==0 and len(st)>3 and not re.match('\t(return|let|var)',st[i]): del st[i]
        elif x==1: st[i:i]=[free(),free()]
        else: st[i:i]=[free()]
        d[k]='\n'.join(st)
        return d
    for _ in range(12): V.append(change(r.choice([V[-1],base,V[-1]])))
    runs=''
    for k in range(N):
        two=r.randrange(N) if r.random()<.4 else None; read=r.choice(['','		let old = all.cur\n','		let old = all.list[i%3]\n'])
        runs+=f'''fn run{k}() -> int {{
	let all = All {{ cur: node(1), other: node(2), list: [node(3), node(4), node(5)], rows: [[1, 2, 3, 4], [2, 3, 4, 5], [3, 4, 5, 6]], leaf: leaf(6), leaves: [leaf(7), leaf(8)], m: {{"k0": node(1), "k1": node(2), "k2": node(3)}}, names: ["a", "b"], fns: [() => 1, () => 2], mk: (i) => node(i+1), pick: (x) => x }}
	var s = 0
	for i in 1..40 {{
{read}		s += f{k}(all, i)
		swap()
		let g0 = all.fns[0]
		let g1 = all.fns[1]
{f"		s += f{two}(all, i+1)" if two is not None else ""}
{'		s += total(old)' if read else ''}
		s = (s*3+sum(all)+g0()+g1())%1000003
		note(s)
	}}
	return s
}}
'''
    def text(d): return types+'\n'.join(F[k][0]+d[k]+'\n}\n' for k in F)+runs
    # the model: each function that has several bodies asks for the version; only the versions that were taken
    def model(used):
        m=types; bodies={k:[] for k in F}
        for k in F:
            for d in [V[n] for n in used]:
                if d[k] not in bodies[k]: bodies[k].append(d[k])
            h=F[k][0]
            if len(bodies[k])==1: m+=h+bodies[k][0]+'\n}\n'; continue
            args=', '.join(x.split(':')[0].strip() for x in h[h.index('(')+1:h.index(')')].split(', '))
            m+=h+'	let v = ver()\n'
            for j,b in enumerate(bodies[k][1:],1):
                c=' || '.join(f'v == {n}' for n,d in enumerate(V) if n in used and d[k]==b); m+=f'	if {c} {{\n		return {k}_{j}({args})\n	}}\n'
            m+=f'	return {k}_0({args})\n}}\n'
            for j,b in enumerate(bodies[k]): m+=h.replace(f'fn {k}(',f'fn {k}_{j}(')+b+'\n}\n'
        return m+runs
    return [text(d) for d in V],model,r.choice([2,3,5,7])
def one(seed,keep=None):
    d=keep or tempfile.mkdtemp(); os.makedirs(d,exist_ok=True)
    vs,m,every=(program if os.environ.get('GEN')=='graph' else gen_rounds.program)(seed)
    for i,v in enumerate(vs): open(f'{d}/v{i}.fdg','w').write(v)
    def go(*a,**e):
        try: return subprocess.run([sys.argv[1],d,str(every),*a],capture_output=True,text=True,errors='replace',env={**os.environ,**e},timeout=60)
        except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a,-99,'slow','')
    res='same'; codes=collections.Counter()
    for tree in ('0','1'):
        e={'FLEDGE_TREE':'1'} if tree=='1' else {}
        x=go(**e)
        if x.returncode==3: res='refused '+x.stderr[:150]; break
        for l in x.stderr.splitlines():
            if l.startswith('reload '): codes[l[7]]+=1
        if x.returncode: res=f'CRASH {x.returncode} tree={tree} {x.stderr[-200:]}'; break
        open(d+'/model.fdg','w').write(m(sorted({0,*map(int,open(d+'/took').read().split())})))
        y=go('model')
        if y.returncode: res=f'MODEL {y.returncode} {y.stderr[:200]}'; break
        if x.stdout!=y.stdout: res=f'DIFFERENT tree={tree}'; break
    if not keep: shutil.rmtree(d)
    return seed,res,codes
if __name__=='__main__':
    if len(sys.argv)>4: print(one(int(sys.argv[2]),sys.argv[4])); sys.exit()
    a,n=int(sys.argv[2]),int(sys.argv[3]); tot=collections.Counter(); rel=collections.Counter()
    with cf.ThreadPoolExecutor(int(os.environ.get('J','4'))) as p:
        for s,res,c in p.map(one,range(a,a+n)):
            tot[res.split()[0]]+=1; rel+=c
            if res!='same' and (not res.startswith('refused') or os.environ.get('V')): print(s,res,flush=True)
    print(dict(tot),'reloads: taken',rel['0'],'errors',rel['1'],'restart',rel['2']); sys.exit(any(k not in('same','refused') for k in tot))
