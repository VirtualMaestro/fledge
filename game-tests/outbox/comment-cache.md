# Comment to the issue "What still makes a frame loop grow: three small programs", about its point 3

Point 3 is worse than I wrote. It isn't only the plans that stay. When a function that gives what it stores is called from another function, the loop frees nothing at all of that call.

I ran into it in `packages/navigation/volume_regions`, where each search left all its lists behind. Reduced:

```
struct Room { doors: [int] }

struct Cache { known: {int: Room} }

fn room(c: Cache, k: int) -> Room {
	if has(c.known, k) { return c.known[k] }
	let r = Room { doors: [k, k+1] }
	c.known[k] = r
	return r
}

fn search(c: Cache, from: int) -> int {
	let list: [int] = []
	for i in 0..500 { push(list, i+from) }
	push(list, len(room(c, from).doors))
	return len(list)
}

fn main() {
	let c = Cache { known: {} }
	var n = 0
	for i in 0..int(args()[0]) { n = (n+search(c, i%4))%1000 }
	print(n)
}
```

Only four rooms are ever made, but the 500 numbers of every `search` stay:

| rounds | peak, `--release` | with the store in a function of its own |
|---|---|---|
| 2,000 | 13 MB | 13 MB |
| 20,000 | 81 MB | 13 MB |
| 200,000 | 785 MB | 13 MB |

The second column is the way around, and it is short: one function stores and gives nothing, the other one reads.

```
fn prepare(c: Cache, k: int) {
	if !has(c.known, k) { c.known[k] = Room { doors: [k, k+1] } }
}

fn room(c: Cache, k: int) -> Room {
	prepare(c, k)
	return c.known[k]
}
```

It helps with `fledge run` and `--release`, not with `--interpret`.

"Get it or make it" is how nearly every game writes a cache of assets, glyphs or paths, so I think this is worth two things. For 1.0, a sentence with this way around under "Limits" in spec/memory.md; I can send it. For 1.1, the loop could take `r` as one that is stored and keep only that. If you see a simpler rule, tell me and I'll try it.
