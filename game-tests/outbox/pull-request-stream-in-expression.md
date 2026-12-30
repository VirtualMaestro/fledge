# A function value made inside `any(q, x => ..)` of a stream is not seen, so memory is freed too early

branch: fix-stream-in-expression
base: main

Hi Alex,

this program ends with `double free or corruption` in `run`, and with FDG1033 in `--interpret` and `--release`:

```
struct Count {
	at: int
}

fn next(c: Count) -> int? {
	if c.at>=1 { return none }
	c.at += 1
	return c.at
}

struct Hub {
	tell: [fn([int])]
	all: [[int]]
}

fn add(h: Hub, f: fn([int])) -> bool {
	push(h.tell, f)
	return true
}

fn nop(a: [int]) {
	if len(a)>5 { print("long") }
}

fn work(h: Hub, i: int) -> int {
	let a = [i, i+1, i+2]
	for t in h.tell { t(a) }
	return a[0]
}

fn main() {
	let h = Hub { tell: [], all: [] }
	add(h, a => nop(a))
	if any(Count { at: 0 }, x => add(h, a => push(h.all, a))) { print("given") }
	var s = 0
	for i in 0..300000 { s = (s+work(h, i))%1000003 }
	var t = 0
	for a in h.all { t = (t+a[0]+a[2])%1000003 }
	print(t)
}
```

`any`, `all`, `sum`, `map`, `filter` and `count` of a stream become a match with a loop in its arm. When that is not the whole value of a `let`, an assignment or a `return`, the match stands in the middle of an expression, and `fast::parts` did not go into the statements of its arms. So `own::makers` never saw the second function value, the type `fn([int])` counted as one that keeps nothing, and the loop freed the arrays.

About 20 other analyses walk with `parts` too and missed the same code. Some had their own case for it, most had not. I changed `parts` itself, so all of them see it now. Some places needed a word more: what is declared in such a block is not a free variable, a check of an index in it doesn't run in every round, `pop` in it stays as it was, its names are of the round (an item of the stream is new, not older data), and a `trim(csv)` in it is not the last use of `csv`.

Test: `tests/ok/stream_inside.fdg` (in a condition, a `while`, the range of a `for`, an argument, an index, in the function of a pipe, and with items that a function keeps). On main it crashes in all modes.

Thanks
