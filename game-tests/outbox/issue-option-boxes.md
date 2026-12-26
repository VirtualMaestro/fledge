# memory: storing a `T` into a `T?` field keeps 16 bytes each time in setters and object pools

Hi Alex,
these two very common patterns grow forever, although neither of them creates an object, a text or an array.

A setter:

```
struct Unit { id: int, tags: [int], target: Unit? }

fn aim(u: Unit, t: Unit) {
	u.target = t
}

fn main() {
	let units = map(range(0, 4), i => Unit { id: i, tags: [i], target: none })
	for f in 0..int(args()[0]) { aim(units[f%4], units[(f+1)%4]) }
	if let t = units[0].target { print(t.id) }
}
```

And an object pool, where nodes only move from one list to the other and back:

```
struct Node { id: int, next: Node? }
struct Pool { free: Node?, used: Node? }

fn main() {
	let p = Pool { free: none, used: none }
	for i in 0..5 { p.free = Node { id: i, next: p.free } }
	for f in 0..int(args()[0]) {
		if let n = p.free {
			p.free = n.next
			n.next = p.used
			p.used = n
		}
		if let n = p.used {
			p.used = n.next
			n.next = p.free
			p.free = n
		}
	}
	if let n = p.free { print(n.id) }
}
```

Peak memory of a release build:

| Rounds | setter | pool |
|---|---|---|
| 400,000 | 13.5 MB | 15.8 MB |
| 1,600,000 | 26.9 MB | 51.8 MB |
| 6,400,000 | 100.8 MB | 197.8 MB |

That is 16 bytes per store. By my math, a game that moves 1000 objects per frame at 60 fps would keep about 3.5 GB an hour. The pool also grows with `fledge run` and `--interpret`.

It looks like the box from `tn_some`: each store of a `Unit` into a `Unit?` makes a new one and the round doesn't free it. For the pool, `FLEDGE_LINEAR=2` prints "not Node: all that could be freed goes with its block".

If the stored value is already a `T?`, there is no new box and memory stays flat at 13.4 MB:

```
let top = p.free
if let n = top {
	p.free = n.next
	n.next = p.used
	p.used = top
}
```

Is this something you want to fix for 1.0, or should it be a known limit? I couldn't find it in `spec/memory.md` or `tests/growth_known.txt`. If it stays, I can send a PR that adds it to "Limits" together with this workaround.

Tested on 3a66fcb, Linux x64.

Cheers
