#!/usr/bin/env python3
"""Which ways to change long-lived data make a loop keep memory: each one in the loop itself and in a function that the
loop calls, alone and with a text made in the same round. Prints the bytes a round that a release build keeps.

Usage: python3 patterns.py FLEDGE   (about 30 s on 4 cores; Linux)"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

PRE = '''enum State { Idle(int), Walk([int], int), Named(str) }
enum Cmd { Take(Item), Drop(Item, int) }
struct Item { id: int, name: str, tags: [int], state: State }
struct Node { id: int, next: Node? }
struct Ring { items: [Item?], head: int, size: int }
struct W { a: [Item], b: [Item], one: Item, fx: [State], undo: [Cmd], log: [str], n: {str: int}, free: Node?, used: Node?, ring: Ring, nums: [int] }
fn item(i: int) -> Item = Item { id: i, name: "n"+str(i), tags: [i], state: Idle(i) }
fn world() -> W {
	let w = W { a: map(range(0, 6), i => item(i)), b: map(range(0, 6), i => item(i)), one: item(9), fx: [Idle(3), Walk([1, 2], 0)], undo: [], log: [], n: {}, free: none, used: none, ring: Ring { items: [none, none, none, none], head: 0, size: 0 }, nums: [] }
	for i in 0..5 { w.free = Node { id: i, next: w.free } }
	return w
}
'''
C = {
'move_direct': 'push(w.b, remove(w.a, 0))\npush(w.a, remove(w.b, 0))',
'move_let': 'let x = remove(w.a, 0)\npush(w.b, x)\nlet y = remove(w.b, 0)\npush(w.a, y)',
'move_let_changed': 'let x = remove(w.a, 0)\nx.id += 1\npush(w.a, x)',
'move_let_text': 'let x = remove(w.a, 0)\nx.name = "m"+str(f)\npush(w.a, x)',
'rebuild_nums': 'let next: [int] = []\nfor i in 0..8 { push(next, i+f%5) }\nw.nums = next',
'rebuild_enums': 'let next: [State] = []\nfor i in 0..4 { push(next, Idle(i+f%5)) }\nw.fx = next',
'filter_items': 'w.a = filter(w.a, x => x.id>=0)',
'state_literal': 'w.one.state = Idle(f)',
'state_match': 'match w.one.state {\n\tIdle(n) => {\n\t\tw.one.state = Walk([f, 2, 3], 0)\n\t}\n\tWalk(p, i) => {\n\t\tif i<len(p) { w.one.state = Walk(p, i+1) } else { w.one.state = Idle(1) }\n\t}\n\tNamed(_) => {}\n}',
'state_old': 'let old = w.one.state\nw.one.state = Idle(f)\nw.a[0].state = old',
'undo_enum': 'push(w.undo, Take(w.a[f%6]))\nif len(w.undo)>8 { remove(w.undo, 0) }',
'log_text': 'push(w.log, "log "+str(f))\nif len(w.log)>8 { remove(w.log, 0) }',
'count_key': 'let k = "k"+str(f%7)\nw.n[k] = get(w.n, k, 0)+1',
'pool_nodes': 'if let n = w.free {\n\tw.free = n.next\n\tn.next = w.used\n\tw.used = n\n}\nif let n = w.used {\n\tw.used = n.next\n\tn.next = w.free\n\tw.free = n\n}',
'ring': 'w.ring.items[f%4] = w.a[f%6]',
'new_item': 'w.one = item(f)',
'new_item_let': 'let x = item(f)\nx.id += 1\nw.one = x',
}
def ind(s, n):
    return ''.join('\t'*n+l+'\n' for l in s.split('\n'))
T = '\t\ttotal += len("text "+str(f+1000000)+" of a frame of the game")\n'
END = '\t}\n\tprint(total+w.a[0].id+len(w.b)+w.one.id+len(w.fx)+len(w.undo)+len(w.log)+len(w.n)+len(w.nums))\n}\n'


def source(body, form, text):
    s = PRE
    if form == "fn":
        s += "fn act(w: W, f: int) {\n" + ind(body, 1) + "}\n"
    s += "fn main() {\n\tlet w = world()\n\tvar total: long = 0\n\tfor f in 0..int(args()[0]) {\n"
    return s + (ind(body, 2) if form == "loop" else "\t\tact(w, f)\n") + (T if text else "") + END


def peak(app, n):
    file = f"{app}.{n}.peak"
    p = subprocess.run([os.path.join(os.path.dirname(app), "peak"), app, str(n)], stdout=subprocess.DEVNULL, env=dict(os.environ, PEAK=file))
    if p.returncode:
        sys.exit(f"{app} {n}: exit {p.returncode}")
    return int(open(file).read()) * 1024


def main():
    fledge = os.path.abspath(sys.argv[1])
    cases = [(name, form, text) for name in C for form in ("loop", "fn") for text in (0, 1)]
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(os.cpu_count()) as pool:
        subprocess.run(["cc", "-O1", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../peak.c"), "-o", os.path.join(d, "peak")], check=True)

        def one(case):
            app = os.path.join(d, "%s_%s_%d" % case)
            with open(app + ".fdg", "w") as f:
                f.write(source(C[case[0]], *case[1:]))
            subprocess.run([fledge, "build", "--release", app + ".fdg", "-o", app], check=True, stdout=subprocess.DEVNULL)
            return (peak(app, 1600000) - peak(app, 400000)) / 1200000
        kept = dict(zip(cases, pool.map(one, cases)))
    print("| Change | in the loop | with a text | in a function | with a text |\n|---|---|---|---|---|")
    for name in C:
        print(f"| {name} | " + " | ".join(f"{kept[name, form, text]:.0f}" for form in ("loop", "fn") for text in (0, 1)) + " |")


main()
