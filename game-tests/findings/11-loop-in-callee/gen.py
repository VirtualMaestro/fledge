# functions that build values under names in loops of their own and store them into the data of a parameter
import random,sys
def gen(seed):
    r=random.Random(seed); body=[]; ind=[1]; vs={}; n=[0]
    def w(s): body.append('\t'*ind[0]+s)
    def fresh(p): n[0]+=1; return f'{p}{n[0]}'
    def txt():
        return r.choice(['"t "+str(k)','"x"','$"n{k} {len(s.log)}"','str(k*7)+"abcdefghijklmnop"','s.name','upper("q"+str(k))'])
    def item(): return f'Item {{ n: {r.choice(["k","1","k+2"])}, name: {txt()} }}'
    def box():  return f'Box {{ item: {item()}, all: {r.choice(["[]","["+item()+"]","["+item()+", "+item()+"]"])}, m: {{}} }}'
    for _ in range(r.randint(1,3)):
        t=r.choice(['arr','box','boxes','item'])
        v=fresh('v'); vs[v]=t
        w({'arr':f'let {v}: [Item] = []','box':f'let {v} = {box()}','boxes':f'let {v}: [Box] = []','item':f'let {v} = {item()}'}[t])
    def st(d):
        v=r.choice(list(vs)); t=vs[v]; c=r.random()
        if t=='arr':
            if c<.55: w(f'push({v}, {item()})')
            elif c<.65: w(f'if len({v})>1 {{ {v}[0] = {item()} }}')
            elif c<.75: w(f'if len({v})>2 {{ pop({v}) }}')
            elif c<.82: w(f'if len({v})>0 {{ {v}[0].name = {txt()} }}')
            elif c<.9: w(f'if len({v})>0 {{ {v}[0].name += {txt()} }}')
            else: w(f'if len({v})>1 {{ remove({v}, 0) }}')
        elif t=='box':
            if c<.25: w(f'{v}.item = {item()}')
            elif c<.5: w(f'push({v}.all, {item()})')
            elif c<.6: w(f'{v}.all = [{item()}]')
            elif c<.7: w(f'{v}.m[{txt()}] = {item()}')
            elif c<.8: w(f'{v}.m["a"] = {item()}')
            elif c<.9: w(f'{v}.item.name = {txt()}')
            else: w(f'if len({v}.all)>1 {{ {v}.all[1] = {item()} }}')
        elif t=='boxes':
            if c<.6: w(f'push({v}, {box()})')
            elif c<.7: w(f'if len({v})>0 {{ {v}[0].item = {item()} }}')
            elif c<.8: w(f'if len({v})>0 {{ push({v}[len({v})-1].all, {item()}) }}')
            elif c<.9: w(f'if len({v})>1 {{ {v}[1] = {box()} }}')
            else: w(f'if len({v})>2 {{ pop({v}) }}')
        else: w(f'{v}.name {r.choice(["=","+="])} {txt()}')
    def block(d):
        for _ in range(r.randint(1,3)):
            c=r.random()
            if d<3 and c<.45:
                i=fresh('i'); w(r.choice([f'for {i} in 0..{r.randint(1,5)} {{',f'for {i} in 0..k%4 {{'])); ind[0]+=1
                if r.random()<.6: w(f'let g{i} = "garbage "+str({i})'); w(f'if len(g{i})>40 {{ print(g{i}) }}')
                block(d+1); ind[0]-=1; w('}')
            elif d<3 and c<.55: w(f'if k%{r.randint(2,3)}==0 {{'); ind[0]+=1; block(d+1); ind[0]-=1; w('}')
            else: st(d)
    block(0)
    if not any('for i' in x for x in body): w('for i9 in 0..3 {'); ind[0]+=1; st(1); ind[0]-=1; w('}')
    put={'arr':['s.items = {}','push(s.rows, {})'],'box':['s.cur = {}','push(s.boxes, {})','s.boxes[0] = {}'],'boxes':['s.boxes = {}'],'item':['push(s.items, {})','s.cur.item = {}']}
    vl=list(vs)
    if len(vl)>1 and r.random()<.4:
        a,b=vl[0],vl[1]
        if vs[b]=='box' and vs[a]=='item': w(f'{b}.item = {a}'); vl.remove(a)
        elif vs[b]=='box' and vs[a]=='arr': w(f'{b}.all = {a}'); vl.remove(a)
        elif vs[b]=='boxes' and vs[a]=='box': w(f'push({b}, {a})'); vl.remove(a)
        elif vs[b]=='arr' and vs[a]=='item': w(f'push({b}, {a})'); vl.remove(a)
    r.shuffle(vl)
    for v in vl:
        if r.random()<.93: w(r.choice(put[vs[v]]).format(v))
    return '''struct Item { n: int, name: str }
struct Box { item: Item, all: [Item], m: {str: Item} }
struct Shop { name: str, items: [Item], rows: [[Item]], cur: Box, boxes: [Box], log: [str] }

fn mk() -> Box = Box { item: Item { n: 0, name: "z" }, all: [], m: {} }

fn one(i: Item) -> int = (i.n*31+len(i.name)*7+(len(i.name)>0 ? int(i.name[len(i.name)-1]) : 0)+int(i.name[0]))%100003

fn sum(s: Shop) -> int {
	var h = 7
	for i in s.items { h = (h*33+one(i))%1000003 }
	for row in s.rows { for i in row { h = (h*35+one(i))%1000003 } }
	for b in s.boxes {
		h = (h*37+one(b.item)+len(b.m))%1000003
		for i in b.all { h = (h*39+one(i))%1000003 }
		for k in keys(b.m) { h = (h*41+one(b.m[k])+int(k[0]))%1000003 }
	}
	h = (h*43+one(s.cur.item))%1000003
	for i in s.cur.all { h = (h*45+one(i))%1000003 }
	for k in keys(s.cur.m) { h = (h*47+one(s.cur.m[k])+int(k[0]))%1000003 }
	return h
}

fn add(s: Shop, k: int) {
'''+'\n'.join(body)+'''
}

fn shop() -> Shop = Shop { name: "shop", items: [], rows: [], cur: mk(), boxes: [mk()], log: [] }

fn trim_it(s: Shop) {
	while len(s.items)>50 { pop(s.items) }
	while len(s.rows)>20 { remove(s.rows, 0) }
	while len(s.boxes)>20 { pop(s.boxes) }
}

fn main() {
	var h = 0
	let s = shop()
	add(s, 3)
	add(s, 4)
	h = sum(s)
	for k in 0..300 {
		add(s, k)
		if k%7==0 { h = (h*3+sum(s))%1000003 }
		trim_it(s)
	}
	for k in 0..200 {
		let y = shop()
		add(y, k)
		add(y, k+1)
		h = (h*3+sum(y))%1000003
	}
	print(h, sum(s))
}
'''
if __name__=='__main__':
    for i in range(int(sys.argv[2]),int(sys.argv[3])): open(f'{sys.argv[1]}/p{i}.fdg','w').write(gen(i))
