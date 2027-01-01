#!/usr/bin/env python3
"""engine_idioms.py FLEDGE.. [NAME..]: small parts of an engine as one would write them (pools, trees, timers, tweens, chunks, undo, paths), each
in a loop of frames. Prints the bytes a frame that a release build keeps (20,000 against 80,000 frames), one column for each
compiler. The live data stays as large, so each number over 1 is a growth. SHOW=NAME prints one."""
import os, subprocess, sys, tempfile, resource, concurrent.futures as cf
P = {}
def add(name, decl, init, step, end): P[name] = decl + "\nfn step(g: G, i: int) {\n" + step.rstrip() + "\n}\n\nfn main() {\n\tlet g = " + init + "\n\tfor i in 0..int(args()[0]) {\n\t\tstep(g, i)\n\t}\n\tprint(" + end + ")\n}\n"
add("particles_swap", "struct Part { pos: [float], life: int, tag: str }\nstruct G { ps: [Part], n: int }",
 "G { ps: [], n: 0 }", """	for k in 0..3 { push(g.ps, Part { pos: [1.0, f32(k)], life: 5+k, tag: $"p{i}" }) }
	var k = 0
	while k<len(g.ps) {
		let p = g.ps[k]
		p.life -= 1
		p.pos[0] += 0.5
		if p.life<=0 {
			g.ps[k] = g.ps[len(g.ps)-1]
			pop(g.ps)
			g.n += 1
		} else {
			k += 1
		}
	}""", "g.n, len(g.ps)")
add("particles_filter", "struct Part { pos: [float], life: int, tag: str }\nstruct G { ps: [Part], n: int }",
 "G { ps: [], n: 0 }", """	for k in 0..3 { push(g.ps, Part { pos: [1.0, f32(k)], life: 5+k, tag: $"p{i}" }) }
	for p in g.ps { p.life -= 1 }
	g.ps = filter(g.ps, p => p.life>0)""", "g.n, len(g.ps)")
add("emitters", "struct Part { pos: [float], life: int }\nstruct Em { ps: [Part], rate: int, name: str }\nstruct G { es: [Em], n: int }",
 'G { es: map(range(0, 4), k => Em { ps: [], rate: k+1, name: $"e{k}" }), n: 0 }', """	for e in g.es {
		for k in 0..e.rate { push(e.ps, Part { pos: [f32(k), 0.0], life: 4 }) }
		let alive: [Part] = []
		for p in e.ps {
			p.life -= 1
			if p.life>0 { push(alive, p) }
		}
		e.ps = alive
	}""", "g.n, len(g.es[1].ps)")
add("timers", "struct Timer { at: int, name: str, args: [int] }\nstruct G { ts: [Timer], log: [str], n: int }",
 "G { ts: [], log: [], n: 0 }", """	push(g.ts, Timer { at: i+5, name: $"t{i}", args: [i, 2] })
	let due = filter(g.ts, t => t.at<=i)
	g.ts = filter(g.ts, t => t.at>i)
	for t in due {
		g.n += t.args[1]
		push(g.log, t.name)
	}
	if len(g.log)>10 { g.log = [] }""", "g.n, len(g.ts)")
add("timers_heap", "struct Timer { at: int, name: str }\nstruct G { ts: [Timer], n: int }",
 "G { ts: [], n: 0 }", """	push(g.ts, Timer { at: i+(i*7)%11, name: $"t{i}" })
	sort_by(g.ts, t => -t.at)
	while len(g.ts)>0 && g.ts[len(g.ts)-1].at<=i {
		let t = pop(g.ts)
		g.n += len(t.name)
	}""", "g.n, len(g.ts)")
add("callbacks", "struct Job { at: int, run: fn(int) -> int }\nstruct G { js: [Job], n: int }",
 "G { js: [], n: 0 }", """	push(g.js, Job { at: i+3, run: x => x+i%5 })
	let left: [Job] = []
	for j in g.js {
		if j.at<=i {
			g.n = (g.n+j.run(1))%1000
		} else {
			push(left, j)
		}
	}
	g.js = left""", "g.n, len(g.js)")
add("tweens", "enum Ease { Linear, Quad, Custom([float]) }\nstruct Tween { from: [float], to: [float], t: int, ease: Ease, next: Tween? }\nstruct G { tw: [Tween], n: float }\nfn tween(i: int, n: int) -> Tween = Tween { from: [0.0, 1.0], to: [f32(i%7), 2.0], t: 0, ease: i%3==0 ? Custom([0.1, 0.9]) : Quad, next: n>0 ? tween(i+1, n-1) : none }",
 "G { tw: [], n: 0.0 }", """	if i%3==0 { push(g.tw, tween(i, 2)) }
	for k in 0..len(g.tw) {
		let w = g.tw[k]
		w.t += 1
		match w.ease {
			Linear => { g.n = w.from[0] }
			Quad => { g.n = w.to[0]*0.5 }
			Custom(c) => { g.n = c[0]+w.to[0] }
		}
		if w.t>=4 {
			if let x = w.next { g.tw[k] = x }
		}
	}
	g.tw = filter(g.tw, w => w.t<4)""", "g.n, len(g.tw)")
add("path_bfs", "struct G { path: [int], n: int }\nfn bfs(w: int, a: int, b: int) -> [int] {\n\tlet prev: {int: int} = {a: -1}\n\tlet open = [a]\n\tvar at = 0\n\twhile at<len(open) {\n\t\tlet c = open[at]\n\t\tat += 1\n\t\tif c==b { break }\n\t\tfor d in [1, -1, w, -w] {\n\t\t\tlet x = c+d\n\t\t\tif x>=0 && x<w*w && !has(prev, x) {\n\t\t\t\tprev[x] = c\n\t\t\t\tpush(open, x)\n\t\t\t}\n\t\t}\n\t}\n\tlet out: [int] = []\n\tvar c = b\n\twhile c>=0 {\n\t\tpush(out, c)\n\t\tc = prev[c]\n\t}\n\treverse(out)\n\treturn out\n}",
 "G { path: [], n: 0 }", """	if len(g.path)==0 { g.path = bfs(6, i%36, (i*7)%36) }
	g.n = (g.n+remove(g.path, 0))%1000""", "g.n")
add("path_star", "struct Node { at: int, cost: int, from: Node? }\nstruct G { path: [int], n: int }\nfn find(w: int, a: int, b: int) -> [int] {\n\tlet open = [Node { at: a, cost: 0, from: none }]\n\tlet seen: {int: bool} = {}\n\twhile len(open)>0 {\n\t\tsort_by(open, n => -n.cost)\n\t\tlet n = pop(open)\n\t\tif n.at==b {\n\t\t\tlet out = [n.at]\n\t\t\tvar c = n.from\n\t\t\twhile true {\n\t\t\t\tif let x = c {\n\t\t\t\t\tpush(out, x.at)\n\t\t\t\t\tc = x.from\n\t\t\t\t} else { break }\n\t\t\t}\n\t\t\treturn out\n\t\t}\n\t\tif has(seen, n.at) { continue }\n\t\tseen[n.at] = true\n\t\tfor d in [1, -1, w, -w] {\n\t\t\tlet x = n.at+d\n\t\t\tif x>=0 && x<w*w { push(open, Node { at: x, cost: n.cost+1, from: n }) }\n\t\t}\n\t}\n\treturn []\n}",
 "G { path: [], n: 0 }", """	if len(g.path)==0 { g.path = find(4, i%16, (i*7)%16) }
	g.n = (g.n+pop(g.path))%1000""", "g.n")
add("scene_graph", "struct Node { name: str, pos: [float], kids: [Node] }\nstruct G { root: Node, n: int }\nfn node(s: str) -> Node = Node { name: s, pos: [0.0, 0.0, 0.0], kids: [] }\nfn count(n: Node) -> int {\n\tvar c = 1\n\tfor k in n.kids { c += count(k) }\n\treturn c\n}",
 'G { root: node("root"), n: 0 }', """	let n = node($"n{i}")
	push(n.kids, node("a"))
	push(n.kids, node("b"))
	push(g.root.kids, n)
	if len(g.root.kids)>5 {
		let old = remove(g.root.kids, 0)
		push(g.root.kids[0].kids, old.kids[0])
		if len(g.root.kids[0].kids)>4 { g.root.kids[0].kids = [] }
	}
	g.n = count(g.root)""", "g.n")
add("quadtree", "struct Quad { kids: [Quad], items: [int], size: int }\nstruct G { q: Quad, n: int }\nfn quad(s: int) -> Quad = Quad { kids: [], items: [], size: s }\nfn put(q: Quad, x: int) {\n\tif len(q.kids)>0 {\n\t\tput(q.kids[x%4], x/4)\n\t\treturn\n\t}\n\tpush(q.items, x)\n\tif len(q.items)>3 && q.size>1 {\n\t\tfor k in 0..4 { push(q.kids, quad(q.size/2)) }\n\t\tfor y in q.items { put(q.kids[y%4], y/4) }\n\t\tq.items = []\n\t}\n}\nfn count(q: Quad) -> int {\n\tvar n = len(q.items)\n\tfor k in q.kids { n += count(k) }\n\treturn n\n}",
 "G { q: quad(8), n: 0 }", """	g.q = quad(8)
	for k in 0..12 { put(g.q, (i*k*7)%64) }
	g.n = count(g.q)""", "g.n")
add("spatial_hash", "struct U { id: int, x: int, near: [int] }\nstruct G { us: [U], cells: {int: [int]}, n: int }",
 "G { us: map(range(0, 12), k => U { id: k, x: k*3, near: [] }), cells: {}, n: 0 }", """	g.cells = {}
	for u in g.us {
		u.x = (u.x+u.id+1)%40
		let c = u.x/10
		if !has(g.cells, c) { g.cells[c] = [] }
		push(g.cells[c], u.id)
	}
	for u in g.us { u.near = filter(g.cells[u.x/10], k => k!=u.id) }""", "len(g.us[0].near)")
add("spatial_keep", "struct U { id: int, x: int }\nstruct G { us: [U], cells: [[U]], n: int }",
 "G { us: map(range(0, 12), k => U { id: k, x: k*3 }), cells: [[], [], [], []], n: 0 }", """	for k in 0..4 { g.cells[k] = [] }
	for u in g.us {
		u.x = (u.x+u.id+1)%40
		push(g.cells[u.x/10], u)
	}
	g.n = len(g.cells[0])""", "g.n")
add("chunks", "struct Chunk { tiles: [int], name: str, mobs: [str] }\nstruct G { cs: {int: Chunk}, at: int, n: int }\nfn chunk(k: int) -> Chunk = Chunk { tiles: map(range(0, 30), x => x*k), name: $\"c{k}\", mobs: [$\"m{k}\"] }",
 "G { cs: {}, at: 0, n: 0 }", """	g.at += 1
	for d in -1..2 {
		if !has(g.cs, g.at+d) { g.cs[g.at+d] = chunk(g.at+d) }
	}
	for k in keys(g.cs) {
		if k<g.at-1 { remove(g.cs, k) }
	}
	g.n = len(g.cs)""", "g.n")
add("undo", "enum Cmd { Move(int, [int]), Name(int, str), Group([Cmd]) }\nstruct G { done: [Cmd], undone: [Cmd], names: [str], n: int }",
 'G { done: [], undone: [], names: ["a", "b"], n: 0 }', """	let c = i%3==0 ? Group([Move(1, [i]), Name(0, $"n{i}")]) : i%3==1 ? Name(1, $"m{i}") : Move(0, [i, 1])
	push(g.done, c)
	g.undone = []
	if i%4==0 { push(g.undone, pop(g.done)) }
	if i%8==0 { push(g.done, pop(g.undone)) }
	if len(g.done)>20 { remove(g.done, 0) }
	match g.done[0] {
		Move(k, v) => { g.n += k+len(v) }
		Name(k, s) => { g.names[k] = s }
		Group(v) => { g.n += len(v) }
	}""", "g.n, len(g.done)")
add("double_buffer", "struct G { a: [[int]], b: [[int]], n: int }",
 "G { a: map(range(0, 6), y => map(range(0, 6), x => (x*y)%2)), b: map(range(0, 6), y => map(range(0, 6), x => 0)), n: 0 }", """	for y in 0..6 { for x in 0..6 { g.b[y][x] = (g.a[(y+1)%6][x]+g.a[y][(x+5)%6]+i)%2 } }
	let t = g.a
	g.a = g.b
	g.b = t""", "g.a[2][3]")
add("double_new", "struct G { a: [[int]], n: int }",
 "G { a: map(range(0, 6), y => map(range(0, 6), x => (x*y)%2)), n: 0 }", """	let next: [[int]] = []
	for y in 0..6 {
		let row: [int] = []
		for x in 0..6 { push(row, (g.a[(y+1)%6][x]+g.a[y][(x+5)%6]+i)%2) }
		push(next, row)
	}
	g.a = next""", "g.a[2][3]")
add("hud", "struct G { lines: [str], cache: {str: str}, n: int }",
 "G { lines: [], cache: {}, n: 0 }", """	g.lines = [$"hp {i%100}", $"gold {i}"]
	var s = ""
	for l in g.lines { s += l+"\\n" }
	g.cache["hud"] = s
	g.n = len(g.cache["hud"])""", "g.n")
add("text_cache", "struct Glyphs { s: str, xs: [int], used: int }\nstruct G { cache: {str: Glyphs}, n: int }\nfn shape(s: str) -> Glyphs = Glyphs { s, xs: map(range(0, len(s)), k => k*8), used: 0 }\nfn get(g: G, s: str, i: int) -> Glyphs {\n\tif !has(g.cache, s) { g.cache[s] = shape(s) }\n\tlet x = g.cache[s]\n\tx.used = i\n\treturn x\n}",
 "G { cache: {}, n: 0 }", """	g.n += len(get(g, $"score {i/3}", i).xs)
	g.n += len(get(g, "title", i).xs)
	if i%16==0 {
		for k in keys(g.cache) { if g.cache[k].used<i-10 { remove(g.cache, k) } }
	}""", "g.n")
add("inventory", "struct Item { kind: str, n: int }\nstruct G { slots: [Item?], n: int }\nfn give(g: G, it: Item) -> bool {\n\tfor k in 0..len(g.slots) {\n\t\tif let s = g.slots[k] {\n\t\t\tif s.kind==it.kind && s.n<5 {\n\t\t\t\ts.n += it.n\n\t\t\t\treturn true\n\t\t\t}\n\t\t} else {\n\t\t\tg.slots[k] = it\n\t\t\treturn true\n\t\t}\n\t}\n\treturn false\n}",
 "G { slots: [none, none, none, none], n: 0 }", """	if !give(g, Item { kind: $"k{i%7}", n: 1 }) {
		g.slots[i%4] = none
		g.n += 1
	}
	let t = g.slots[0]
	g.slots[0] = g.slots[1]
	g.slots[1] = t""", "g.n")
add("fsm", "enum S { Idle(int), Chase([int], int), Flee(str) }\nstruct U { s: S, hist: [S] }\nstruct G { us: [U], n: int }\nfn more(p: [int], i: int) -> [int] {\n\tlet q = copy(p)\n\tpush(q, i)\n\treturn q\n}\nfn next(s: S, i: int) -> S = match s {\n\tIdle(t) => t>2 ? Chase([i, t], i) : Idle(t+1)\n\tChase(p, t) => len(p)>4 ? Flee($\"f{t}\") : Chase(more(p, i), t)\n\tFlee(_) => Idle(0)\n}",
 "G { us: map(range(0, 3), k => U { s: Idle(k), hist: [] }), n: 0 }", """	for u in g.us {
		push(u.hist, u.s)
		if len(u.hist)>4 { remove(u.hist, 0) }
		u.s = next(u.s, i)
	}""", "len(g.us[0].hist)")
add("events_bus", "enum Ev { Hit(int, int), Say(str), Spawn([int]) }\nstruct G { now: [Ev], later: [Ev], subs: {str: [fn(Ev) -> int]}, n: int }\nfn power(e: Ev) -> int = match e {\n\tHit(a, _) => a\n\t_ => 2\n}",
 'G { now: [], later: [], subs: {"a": [e => 1, power]}, n: 0 }', """	push(g.later, Hit(i%5, 1))
	push(g.later, Say($"s{i}"))
	push(g.later, Spawn([i, i]))
	g.now = g.later
	g.later = []
	for e in g.now {
		for f in g.subs["a"] { g.n = (g.n+f(e))%1000 }
	}""", "g.n")
add("ecs", "struct Pos { v: [float] }\nstruct Name { s: str }\nstruct G { pos: {int: Pos}, name: {int: Name}, live: [int], id: int, n: int }",
 "G { pos: {}, name: {}, live: [], id: 0, n: 0 }", """	let e = g.id
	g.id += 1
	push(g.live, e)
	g.pos[e] = Pos { v: [0.0, 1.0] }
	if e%2==0 { g.name[e] = Name { s: $"e{e}" } }
	for x in g.live { g.pos[x].v[0] += 1.0 }
	if len(g.live)>20 {
		let d = remove(g.live, (i*7)%20)
		remove(g.pos, d)
		if has(g.name, d) { remove(g.name, d) }
	}""", "len(g.pos), len(g.name) < 40")
add("sparse_set", "struct Comp { owner: int, data: [int] }\nstruct G { dense: [Comp], at: {int: int}, id: int, n: int }",
 "G { dense: [], at: {}, id: 0, n: 0 }", """	g.at[g.id] = len(g.dense)
	push(g.dense, Comp { owner: g.id, data: [i, i+1] })
	g.id += 1
	if len(g.dense)>10 {
		let k = g.dense[(i*3)%10].owner
		let p = g.at[k]
		let last = pop(g.dense)
		if p<len(g.dense) {
			g.dense[p] = last
			g.at[last.owner] = p
		}
		remove(g.at, k)
	}""", "len(g.dense), len(g.at)")
add("pool_reuse", "struct Shot { on: bool, trail: [int], tag: str }\nstruct G { free: [Shot], live: [Shot], n: int }",
 'G { free: map(range(0, 8), k => Shot { on: false, trail: [], tag: "" }), live: [], n: 0 }', """	if len(g.free)>0 {
		let s = pop(g.free)
		s.on = true
		s.trail = [i]
		s.tag = $"s{i}"
		push(g.live, s)
	}
	for k in 0..len(g.live) { push(g.live[k].trail, i) }
	if len(g.live)>4 {
		let s = remove(g.live, 0)
		s.on = false
		push(g.free, s)
	}""", "len(g.live)")
add("anim", "struct Clip { name: str, keys: [[float]] }\nstruct Inst { clip: Clip, t: int, pose: [float] }\nstruct G { clips: {str: Clip}, run: [Inst], n: float }",
 'G { clips: {"a": Clip { name: "a", keys: [[0.0, 1.0], [1.0, 2.0]] }, "b": Clip { name: "b", keys: [[3.0, 1.0], [1.0, 5.0]] }}, run: [], n: 0.0 }', """	if i%4==0 { push(g.run, Inst { clip: g.clips[i%8==0 ? "a" : "b"], t: 0, pose: [0.0, 0.0] }) }
	for r in g.run {
		r.t += 1
		let a = r.clip.keys[r.t%2]
		r.pose = map(a, x => x*0.5)
		g.n = r.pose[0]
	}
	if len(g.run)>6 { g.run = g.run[3..] }""", "g.n")
add("blend_tree", "enum T { Clip([float]), Mix(T, T, float) }\nstruct G { t: T, out: [float] }\nfn ev(t: T) -> [float] = match t {\n\tClip(v) => map(v, x => x+1.0)\n\tMix(a, b, w) => mix2(ev(a), ev(b), w)\n}\nfn mix2(a: [float], b: [float], w: float) -> [float] = map(range(0, len(a)), k => a[k]*(1.0-w)+b[k]*w)",
 "G { t: Mix(Clip([1.0, 2.0]), Mix(Clip([0.0, 0.0]), Clip([4.0, 4.0]), 0.5), 0.25), out: [] }", """	g.out = ev(g.t)
	if i%10==0 { g.t = Mix(Clip([1.0, f32(i%3)]), Mix(Clip([0.0, 0.0]), Clip([4.0, 4.0]), 0.5), 0.25) }""", "len(g.out)")
add("net_snap", "struct Snap { tick: int, pos: {int: [int]}, acks: [int] }\nstruct G { snaps: [Snap], n: int }",
 "G { snaps: [], n: 0 }", """	let s = Snap { tick: i, pos: {}, acks: [] }
	for k in 0..4 { s.pos[k] = [i, k] }
	push(s.acks, i-1)
	push(g.snaps, s)
	if len(g.snaps)>8 { g.snaps = g.snaps[len(g.snaps)-8..] }
	let base = g.snaps[0]
	for k in keys(s.pos) { if s.pos[k][0]!=base.pos[k][0] { g.n += 1 } }""", "g.n")
add("replay_ring", "struct In { keys: [str], tick: int }\nstruct G { ring: [In?], n: int }",
 "G { ring: [none, none, none, none, none, none], n: 0 }", """	let keys: [str] = []
	if i%2==0 { push(keys, "jump") }
	if i%3==0 { push(keys, $"k{i%9}") }
	g.ring[i%6] = In { keys, tick: i }
	if let x = g.ring[(i+1)%6] { g.n += len(x.keys) }""", "g.n")
add("dialog", "struct Line { who: str, text: str, next: [int] }\nstruct G { box: Line?, hist: [Line], n: int }\nfn line(i: int) -> Line = Line { who: $\"npc{i%3}\", text: $\"hello {i}\", next: [i+1] }",
 "G { box: none, hist: [], n: 0 }", """	if let b = g.box {
		push(g.hist, b)
		if len(g.hist)>5 { remove(g.hist, 0) }
		g.box = b.next[0]%4==0 ? none : line(b.next[0])
	} else {
		g.box = line(i)
	}""", "len(g.hist)")
add("quests", "enum St { Todo, Active(int), Done(str) }\nstruct Q { id: int, st: St, goals: [str] }\nstruct G { qs: {str: Q}, n: int }",
 "G { qs: {}, n: 0 }", """	let k = $"q{i%6}"
	if !has(g.qs, k) { g.qs[k] = Q { id: i, st: Todo, goals: [$"g{i}"] } }
	let q = g.qs[k]
	q.st = match q.st {
		Todo => Active(i)
		Active(t) => i-t>10 ? Done($"at {i}") : Active(t)
		Done(_) => Todo
	}
	if i%50==0 { remove(g.qs, k) }""", "len(g.qs)")
add("loot_table", "struct Drop { item: str, n: int }\nstruct G { floor: [Drop], best: Drop?, n: int }\nfn roll(i: int) -> [Drop] {\n\tlet out: [Drop] = []\n\tfor k in 0..i%3 { push(out, Drop { item: $\"i{k}\", n: k+i%4 }) }\n\treturn out\n}",
 "G { floor: [], best: none, n: 0 }", """	for d in roll(i) {
		push(g.floor, d)
		if let b = g.best { if d.n>b.n { g.best = d } } else { g.best = d }
	}
	if len(g.floor)>12 {
		g.floor = []
		g.best = none
	}""", "len(g.floor)")
add("save_json", "struct U { name: str, pos: [int], tags: {str: int} }\nstruct G { us: [U], n: int }",
 'G { us: map(range(0, 3), k => U { name: $"u{k}", pos: [k, k], tags: {"a": k} }), n: 0 }', """	if i%10==0 {
		let s = json.write(g.us)
		g.n = len(s)
	}
	g.us[i%3].pos = [i, 1]
	g.us[i%3].tags["a"] = i""", "g.n")
add("mesh_build", "struct Mesh { verts: [float], idx: [int] }\nstruct G { m: {int: Mesh}, dirty: [int], n: int }\nfn build(k: int, i: int) -> Mesh {\n\tlet m = Mesh { verts: [], idx: [] }\n\tfor q in 0..4+i%3 {\n\t\tlet b = len(m.verts)/3\n\t\tfor v in [0.0, 1.0, f32(k)] { push(m.verts, v) }\n\t\tpush(m.idx, b)\n\t}\n\treturn m\n}",
 "G { m: {}, dirty: [], n: 0 }", """	push(g.dirty, i%5)
	for k in g.dirty { g.m[k] = build(k, i) }
	g.dirty = []
	g.n = len(g.m[i%5].verts)""", "len(g.m)")
add("draw_list", "struct Cmd { tex: str, rect: [float], z: int }\nstruct G { cmds: [Cmd], batches: [[Cmd]], n: int }",
 "G { cmds: [], batches: [], n: 0 }", """	g.cmds = []
	for k in 0..8 { push(g.cmds, Cmd { tex: $"t{k%3}", rect: [0.0, 1.0], z: (k*5+i)%7 }) }
	sort_by(g.cmds, c => c.z)
	g.batches = []
	var last = ""
	for c in g.cmds {
		if c.tex!=last {
			push(g.batches, [])
			last = c.tex
		}
		push(g.batches[len(g.batches)-1], c)
	}
	g.n = len(g.batches)""", "g.n>0")
add("rope_links", "struct Seg { pos: [float], prev: Seg? }\nstruct G { tail: Seg, n: int }",
 "G { tail: Seg { pos: [0.0], prev: none }, n: 0 }", """	g.tail = Seg { pos: [f32(i%9)], prev: g.tail }
	var at = g.tail
	var n = 0
	while true {
		n += 1
		if let p = at.prev {
			if n>5 {
				at.prev = none
				break
			}
			at = p
		} else { break }
	}
	g.n = n""", "g.n")
add("lru", "struct Tex { name: str, px: [int] }\nstruct G { order: [str], m: {str: Tex}, n: int }",
 "G { order: [], m: {}, n: 0 }", """	let k = $"t{((i%23)*(i%23))%23}"
	if has(g.m, k) {
		for j in 0..len(g.order) {
			if g.order[j]==k {
				remove(g.order, j)
				break
			}
		}
	} else {
		g.m[k] = Tex { name: k, px: map(range(0, 20), x => x) }
	}
	push(g.order, k)
	if len(g.order)>8 { remove(g.m, remove(g.order, 0)) }""", "len(g.m)")
add("actions_match", "enum Act { Go([int]), Eat(str), Wait(int) }\nstruct U { q: [Act], log: str }\nstruct G { us: [U], n: int }",
 'G { us: [U { q: [], log: "" }, U { q: [], log: "" }], n: 0 }', """	for u in g.us {
		if len(u.q)<3 {
			push(u.q, Go([i, 1]))
			push(u.q, Eat($"f{i}"))
			push(u.q, Wait(1))
		}
		match remove(u.q, 0) {
			Go(p) => { g.n += p[1] }
			Eat(s) => { u.log = s }
			Wait(t) => { if t>0 { insert(u.q, 0, Wait(t-1)) } }
		}
	}""", "g.n")
add("split_merge", "struct Blob { cells: [int], name: str }\nstruct G { bs: [Blob], n: int }",
 'G { bs: [Blob { cells: [1, 2, 3, 4, 5, 6, 7, 8], name: "b" }], n: 0 }', """	if len(g.bs)<4 {
		let b = g.bs[0]
		let h = len(b.cells)/2
		push(g.bs, Blob { cells: b.cells[h..], name: $"{i}" })
		b.cells = b.cells[..h]
	} else {
		let x = pop(g.bs)
		for c in x.cells { push(g.bs[0].cells, c) }
		let y = pop(g.bs)
		for c in y.cells { push(g.bs[0].cells, c) }
	}""", "len(g.bs)")
E = {k: v for k, v in os.environ.items() if not k.endswith("_BASE_URL")}
PEAK = tempfile.mkdtemp()+"/peak"; subprocess.run(["cc", "-O1", "-w", os.path.dirname(os.path.abspath(__file__))+"/peak.c", "-o", PEAK], check=True)
def one(a):
    name, c = a
    with tempfile.TemporaryDirectory() as d:
        open(d+"/a.fdg", "w").write(P[name])
        r = subprocess.run([c, "build", "--release", d+"/a.fdg", "-o", d+"/a"], capture_output=True, text=True, env=E)
        if r.returncode: return "build: "+(r.stdout+r.stderr)[:400]
        m = []
        for n in (20000, 80000):
            x = subprocess.run([PEAK, d+"/a", str(n)], capture_output=True, text=True)
            x = (x.stdout+" "+x.stderr).split(None, 1)
            if not x or not x[0].isdigit(): return "run: "+" ".join(x)[:300]
            m.append(int(x[0]))
        return round((m[1]-m[0])*1024/60000, 1)
if __name__ == "__main__":
    if os.environ.get("SHOW"): print(P[os.environ["SHOW"]]); sys.exit()
    cs = [a for a in sys.argv[1:] if a not in P]; names = [a for a in sys.argv[1:] if a in P] or list(P)
    with cf.ThreadPoolExecutor(int(os.environ.get("J", "3"))) as ex:
        got = list(ex.map(one, [(n, c) for n in names for c in cs]))
    for k, n in enumerate(names): print(f"{n:18}", *(f"{x:>8}" for x in got[k*len(cs):(k+1)*len(cs)]))
