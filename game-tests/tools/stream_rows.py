#!/usr/bin/env python3
# stream_rows.py DIR N writes programs: streams whose items are arrays made in the round (Gen) or rows of older data (Each)
import sys, os
PRE = '''struct Gen {
	at: int
	to: int
}

fn next(g: Gen) -> [int]? {
	if g.at>=g.to { return none }
	g.at += 1
	return [g.at, g.at+1, g.at+2]
}

fn gen(i: int) -> Gen = Gen { at: i, to: i+2 }

struct Row {
	id: int
	vals: [int]
	name: str
}

struct Each {
	rows: [Row]
	at: int
}

fn each_next(e: Each) -> Row? {
	if e.at>=len(e.rows) { return none }
	e.at += 1
	return e.rows[e.at-1]
}

fn each(h: Hub) -> Each = Each { rows: h.rows, at: 0 }

struct Fresh {
	at: int
}

fn fresh_next(f: Fresh) -> Row? {
	if f.at>=2 { return none }
	f.at += 1
	return Row { id: f.at, vals: [f.at, 2*f.at], name: $"fresh {f.at}" }
}

struct Hub {
	tell: [fn([int])]
	all: [[int]]
	rows: [Row]
	picked: [Row]
	byid: {int: [int]}
	last: [int]
	cur: Row
}

fn hub() -> Hub {
	let h = Hub { tell: [], all: [[5, 5, 5]], rows: [], picked: [], byid: {}, last: [6, 6, 6], cur: Row { id: 0, vals: [1], name: "cur" } }
	for i in 0..4 { push(h.rows, Row { id: i, vals: [i, i+1], name: $"row {i}" }) }
	return h
}

fn store(h: Hub, a: [int]) -> bool {
	push(h.all, a)
	return len(a)>3
}

fn setlast(h: Hub, a: [int]) -> bool {
	h.last = a
	return len(a)>3
}

fn first(h: Hub, a: [int]) -> bool {
	h.all[0] = a
	return false
}

fn put(h: Hub, k: int, a: [int]) -> bool {
	h.byid[k%50] = a
	return false
}

fn addrow(h: Hub, a: [int]) -> bool {
	if len(h.rows)<40 { push(h.rows, Row { id: a[0], vals: a, name: "new" }) }
	return false
}

fn rowvals(h: Hub, a: [int]) -> bool {
	h.rows[a[0]%len(h.rows)].vals = a
	return false
}

fn tellall(h: Hub, a: [int]) -> bool {
	for t in h.tell { t(a) }
	return false
}

fn setvals(r: Row, i: int) -> bool {
	r.vals = [i, i+1, i+2]
	return false
}

fn rename(r: Row, i: int) -> bool {
	r.name = r.name[0..3]+str(i)
	return false
}

fn pick(h: Hub, r: Row) -> bool {
	if len(h.picked)<60 { push(h.picked, r) }
	return false
}

fn cur(h: Hub, r: Row) -> bool {
	h.cur = r
	return false
}

fn takevals(h: Hub, r: Row) -> bool {
	h.last = r.vals
	return false
}

fn swap(h: Hub, r: Row) -> bool {
	h.rows[0] = r
	return false
}

fn digest(h: Hub) -> int {
	var t = 0
	for a in h.all { for v in a { t = (t*31+v)%1000003 } }
	for r in h.rows {
		t = (t*31+r.id+len(r.name))%1000003
		for v in r.vals { t = (t*31+v)%1000003 }
		for c in r.name { t = (t*31+c)%1000003 }
	}
	for r in h.picked {
		t = (t*31+r.id+len(r.name))%1000003
		for v in r.vals { t = (t*31+v)%1000003 }
	}
	for k in keys(h.byid) { for v in h.byid[k] { t = (t*31+v+k)%1000003 } }
	for v in h.last { t = (t*31+v)%1000003 }
	t = (t*31+h.cur.id+len(h.cur.name))%1000003
	for v in h.cur.vals { t = (t*31+v)%1000003 }
	return t
}
'''
# (stream expression, item name, body)
BODIES = {
 'g_store': ('gen(i)', 'store(h, x)'),
 'g_setlast': ('gen(i)', 'setlast(h, x)'),
 'g_first': ('gen(i)', 'first(h, x)'),
 'g_put': ('gen(i)', 'put(h, i, x)'),
 'g_addrow': ('gen(i)', 'addrow(h, x)'),
 'g_rowvals': ('gen(i)', 'rowvals(h, x)'),
 'g_tell': ('gen(i)', 'tellall(h, x)'),
 'g_wrap': ('gen(i)', 'store(h, [x[0], i])'),
 'g_copy': ('gen(i)', 'setlast(h, copy(x))'),
 'g_cond': ('gen(i)', '(x[0]%2==0 ? setlast(h, x) : store(h, x))'),
 'g_and': ('gen(i)', 'len(x)>2&&put(h, x[1], x)'),
 'e_setvals': ('each(h)', 'setvals(x, i)'),
 'e_rename': ('each(h)', 'rename(x, i)'),
 'e_pick': ('each(h)', 'pick(h, x)'),
 'e_cur': ('each(h)', 'cur(h, x)'),
 'e_takevals': ('each(h)', 'takevals(h, x)'),
 'e_swap': ('each(h)', 'swap(h, x)'),
 'e_storevals': ('each(h)', 'store(h, x.vals)'),
 'f_pick': ('Fresh { at: 0 }', 'pick(h, x)'),
 'f_cur': ('Fresh { at: 0 }', 'cur(h, x)'),
 'f_takevals': ('Fresh { at: 0 }', 'takevals(h, x)'),
 'f_swap': ('Fresh { at: 0 }', 'swap(h, x)'),
 'f_setvals': ('Fresh { at: 0 }', 'setvals(x, i)&&pick(h, x)'),
 'f_storevals': ('Fresh { at: 0 }', 'store(h, x.vals)'),
 'n_store': ('gen(i)', 'any(gen(x[0]), y => store(h, y))'),
 'n_setlast': ('gen(i)', 'int(sum(gen(x[0]), y => setlast(h, x[0]>y[0] ? x : y) ? 1 : 0))>9'),
}
CTX = {
 'if': 'if any({Q}, x => {B}) { s += 1 }',
 'ifall': 'if all({Q}, x => !{B}) { s += 2 }',
 'while': 'var w = 0\n\t\twhile w<2&&!any({Q}, x => {B}) { w += 1 }',
 'sum': 's += int(sum({Q}, x => {B} ? 3 : 1))+1',
 'and': 'let b = i%2==0&&any({Q}, x => {B})\n\t\tif b { s += 1 }',
 'tern': 's += i%3==0 ? int(sum({Q}, x => {B} ? 1 : 0)) : len(filter({Q}, x => {B}))',
 'arg': 's += one(any({Q}, x => {B}), i)',
 'lenmap': 's += len(map({Q}, x => {B} ? 1 : 2))+int(count({Q}, x => {B}))',
 'forb': 'for k in 0..int(sum({Q}, x => {B} ? 1 : 2)) { s += k }',
 'each': 'for v in map({Q}, x => {B} ? 1 : 2) { s += v }',
 'assert': 'assert !any({Q}, x => {B})||i<0',
 'elseif': 'if i%5==9 { s += 9 } else if any({Q}, x => {B}) { s += 1 }',
 'stmt': 'let b = any({Q}, x => {B})\n\t\tif b { s += 1 }',
}
MAIN = '''
fn one(b: bool, i: int) -> int = b ? i%7 : 1

fn round(h: Hub, i: int) -> int {
	var s = 0
	let junk = array(i%9*40+4, 7)
	s += h.last[0]+h.all[0][0]+h.cur.vals[0]+h.rows[0].vals[0]+len(h.rows[1].name)
	{C}
	return s+junk[1]%3
}

fn main() {
	let h = hub()
	push(h.tell, a => push(h.all, a))
	var s = 0
	for i in 0..{N} {
		let more = array(i%7*30+4, 9)
		s = (s+round(h, i)+more[0])%1000003
	}
	print(s)
	print(len(h.all)+len(h.rows)+len(h.picked))
	print(digest(h))
}
'''
MAIN2 = '''
fn one(b: bool, i: int) -> int = b ? i%7 : 1

fn main() {
	let h = hub()
	push(h.tell, a => push(h.all, a))
	var s = 0
	for i in 0..{N} {
		let junk = array(i%9*40+4, 7)
		s += h.last[0]+h.all[0][0]+h.cur.vals[0]+h.rows[0].vals[0]+len(h.rows[1].name)
		{C}
		s = (s+junk[1]%3)%1000003
	}
	print(s)
	print(len(h.all)+len(h.rows)+len(h.picked))
	print(digest(h))
}
'''
out = sys.argv[1]
n = sys.argv[2] if len(sys.argv) > 2 else '2000'
os.makedirs(out, exist_ok=True)
for ck, c in CTX.items():
    for bk, (q, b) in BODIES.items():
        for mk, m in (('f', MAIN), ('m', MAIN2)):
            body = m.replace('{C}', c).replace('{B}', b).replace('{Q}', q).replace('{N}', n)
            if mk == 'f':
                body = body.replace('\n\t\t', '\n\t')
            open(f'{out}/{ck}_{bk}_{mk}.fdg', 'w').write(PRE + body)
