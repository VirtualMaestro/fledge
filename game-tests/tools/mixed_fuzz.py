# mixed_fuzz.py SEED [N]: states whose parts are partly there already and partly new, chosen by `? :`, `match` and `??`, stored
# into units in a frame loop; everything that can be reached is read after each round, and so are variables of the round.
import random,sys
r=random.Random(int(sys.argv[1])); N=int(sys.argv[2]) if len(sys.argv)>2 else 90; c=r.choice
print('''enum State { Idle(int), Walk([int], int), Chase(Unit, [int]), Hold(Bag, Unit), Two([int], [str]), Many([Bag], int) }

struct Bag { n: int, xs: [int], name: str, back: Bag? }

struct Unit { id: int, path: [int], state: State, last: State, bag: Bag, spare: Bag?, log: [State] }

struct Game { units: [Unit], bags: [Bag], best: State, sum: int }

fn add(g: Game, x: int) { g.sum = (g.sum*31+x)%1000003 }
fn path(i: int) -> [int] = map(range(0, 1+i%7), k => k*i)
fn bag(i: int) -> Bag = Bag { n: i, xs: path(i+1), name: "b"+str(i), back: none }
fn deep(i: int) -> Bag = Bag { n: i, xs: [i], name: "d"+str(i), back: bag(i+1) }
fn spare(u: Unit, i: int) -> Bag? {
	if i%3==0 { return none }
	return i%3==1 ? some_bag(i) : u.spare
}
fn some_bag(i: int) -> Bag? = bag(i)
fn seen(g: Game, xs: [int]) { for x in xs { add(g, x) } }
fn seen_bag(g: Game, b: Bag) {
	add(g, b.n+len(b.name))
	seen(g, b.xs)
	if let k = b.back { add(g, k.n+len(k.xs)) }
}
fn see(g: Game, s: State) {
	match s {
		Idle(n) => add(g, n)
		Walk(p, n) => {
			seen(g, p)
			add(g, n)
		}
		Chase(u, p) => {
			add(g, u.id)
			seen(g, p)
		}
		Hold(b, u) => {
			seen_bag(g, b)
			add(g, u.id)
		}
		Two(p, t) => {
			seen(g, p)
			for x in t { add(g, len(x)) }
		}
		Many(bs, n) => {
			for b in bs { seen_bag(g, b) }
			add(g, n)
		}
	}
}
''')
cnt=[0]; OLD=r.choice([.05,.05,.3,.7,1])
def unit(): return c(['u','v','g.units[i%4]','g.units[(i+1)%4]'])
def ints(new): return c(['path(i)','[i, 1]','copy(u.path)','v.path[0..len(v.path)/2]','map(u.path, x => x+1)','filter(v.path, x => x%2==0)','[]']) if new else c(['u.path','v.path','u.bag.xs','ps'])
def bg(new): return c(['bag(i)','deep(i)','Bag { n: i, xs: [i], name: "n", back: none }',f'Bag {{ n: 1, xs: {ints(1)}, name: "m"+str(i), back: none }}']) if new else c(['u.bag','v.bag','g.bags[i%3]','bb'])
def lit(style):
    n=lambda: r.random()<style
    return c([lambda:f'Idle({c(["i%9","3"])})',lambda:f'Walk({ints(n())}, i%5)',lambda:f'Chase({unit()}, {ints(n())})',lambda:f'Hold({bg(n())}, {unit()})',lambda:f'Two({ints(n())}, ["t"+str(i)])',lambda:f'Many([{bg(n())}, {bg(n())}], i%3)',lambda:'Many([], 0)'])()
def cond(): return c(['i%2==0','i%3==0','len(u.path)>2','v.id>1','g.sum%3==0'])
def val(d,style):
    k=r.random()
    if d<3 and k<.55: return f'{cond()} ? {val(d+1,style)} : {val(d+1,style)}'
    if r.random()<OLD: return c(['u.state','v.last','g.best','v.state'])
    return lit(style)
def bags(d=0): return f'{cond()} ? {bags(d+1)} : {bags(d+1)}' if d==0 or d<3 and r.random()<.4 else bg(r.random()>OLD)
def stmts(d=0):
    k=r.randrange(12); style=c([1,1,1,.8,.5]); to=c(['u.state','u.state','u.last','v.state','g.best','g.units[i%4].last'])
    if k<5: return f'{to} = {val(0,style)}'
    if k==5: return f'match i%4 {{ 0 => {{ {to} = {val(1,style)} }} 1 => {{ {to} = {val(1,style)} }} _ => {{}} }}'
    if k==6: cnt[0]+=1; return f'let m{cnt[0]} = {val(0,style)}\n\t\t{to} = m{cnt[0]}\n\t\tsee(g, m{cnt[0]})'
    if k==7: return f'push(u.log, {val(0,style)})\n\t\tif len(u.log)>4 {{ {c(["u.log = []","remove(u.log, 0)","pop(u.log)","u.log = u.log[2..]"])} }}'
    if k==8: return c([f'u.path = {cond()} ? {ints(1)} : {ints(r.random()<.8)}',f'u.bag = {bags()}',f'g.bags[i%3] = {bags()}',f'u.bag = Bag {{ n: i, xs: {ints(1)}, name: "k", back: {cond()} ? none : {c(["bag(i)","u.bag","deep(i)"])} }}',f'u.bag = spare(u, i) ?? {bg(r.random()<.7)}',f'u.spare = {cond()} ? none : some_bag(i)'])
    if k==9: return c(['push(u.path, i)\n\t\tif len(u.path)>9 { u.path = [] }','g.bags[i%3] = bag(i)','push(ps, 7)\n\t\tif len(ps)>12 { u.path = [1] }'])
    if k==10: cnt[0]+=1; return f'let n{cnt[0]} = i%4\n\t\t{to} = match n{cnt[0]} {{ 0 => {lit(style)}, 1 => {lit(style)}, _ => {lit(style)} }}'
    return f'if {cond()} {{ {stmts(d+1)} }}' if d<2 else f'{to} = {lit(1)}'
body='\n\t\t'.join(stmts() for _ in range(r.randint(1,4)))
infn=r.random()<.5
head='let v = g.units[(i+2)%4]\n\t\tlet ps = u.path\n\t\tlet bb = v.bag\n\t\tlet before = u.state\n\t\t'
tail='\n\t\tlet waste = map(range(0, 3+i%5), k => [k, 77, 78])\n\t\tadd(g, len(waste))\n\t\tsee(g, before)\n\t\tseen(g, ps)\n\t\tseen_bag(g, bb)'
if infn: print('fn think(g: Game, u: Unit, i: int) {\n\t\t'+head+body+tail+'\n}\n')
print('''fn main() {
	let g = Game { units: [], bags: [bag(1), bag(2), deep(3)], best: Idle(0), sum: 0 }
	for i in 0..4 { push(g.units, Unit { id: i, path: path(i), state: Idle(i), last: Idle(0), bag: bag(i), spare: none, log: [] }) }''')
print(f'\tfor i in 0..{N} {{\n\t\tlet u = g.units[i*7%4]\n\t\t'+('think(g, u, i)' if infn else head+body+tail))
print('''		for x in g.units {
			see(g, x.state)
			see(g, x.last)
			seen(g, x.path)
			seen_bag(g, x.bag)
			if let b = x.spare { seen_bag(g, b) }
			for s in x.log { see(g, s) }
		}
		for b in g.bags { seen_bag(g, b) }
		see(g, g.best)
		if i%10==0 { print(g.sum) }
	}
	print(g.sum)
}''')
