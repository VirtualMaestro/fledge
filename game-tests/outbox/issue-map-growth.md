# A map that grows moves all its entries in one store: a way to reserve room?

Hi Alex,
spec/memory.md and the table in spec/stability.md promise "no collector, no pauses". That holds for freeing. There is one pause of another kind that a game will meet: a map that is full doubles its table and puts every entry into the new one, all inside a single `m[k] = v`.

So the store of the 262,145th key moves 262,144 entries, the one after a million a million. The time doubles with each step, and from some hundred thousand entries on a single store takes a good part of a frame of 16 ms, or more than one. This prints them:

```
use time

fn main() {
	let m: {int: int} = {}
	var worst: long = 0
	for i in 0..4200000 {
		let a = time.monotonic()
		m[i] = i
		let d = time.monotonic()-a
		if d>worst*3/2&&d>1000000 {
			worst = d
			print($"entry {i}: {d/1000} us")
		}
	}
	print(len(m))
}
```

I give no numbers, mine come from a shared cloud machine. The places are what counts: always a power of two. An array that grows with `push` is far less of a problem, since it only copies one block.

Every hash table does this, so I don't call it a bug. But an engine wants to pay at load time, and I found no page that says how. There is a way today, by accident: a map keeps its table when keys are removed, so this makes room for a million entries, and later stores have no long pause:

```
	for i in 0..1000000 { m[-1-i] = 0 }
	for i in 0..1000000 { remove(m, -1-i) }
```

My question is what you want here:

1. Only say it in the spec: that a map moves its entries when it doubles, and that a removed key leaves its room. Then the trick above is something one can rely on.
2. A call for it, such as `reserve(m, n)` for maps and arrays. `tn_map_new(n)` in the runtime takes a size already, so there is not much missing.
3. Leave it, and big worlds use arrays with the id as index.

For 1.0 I would take 1, it is two sentences, and 2 later if AIVERSE needs it. I can write either.

Cheers
