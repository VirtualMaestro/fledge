# Objects that come and go in a map: two loops that keep every one of them

Hi Alex,

things that appear and disappear by id are a common shape in a game. In two forms of it each removed object stays in memory. `spec/memory.md` names a limit near this one (a function that `remove`s old keys before it stores, for 1.1), but not these two, so maybe they belong on the same list.

**1. A function that only removes.**

```
struct B { x, y: f64, name: str }
struct W { all: {int: B}, log: str }

fn kill(w: W, r: int) { remove(w.all, r) }

fn main() {
	let n = int(args()[0])
	let w = W { all: {}, log: "" }
	for r in 0..n {
		w.all[r] = B { x: f64(r), y: 1.0, name: "n"+str(r) }
		if r>=100 { kill(w, r-100) }
		w.log = "round "+str(r)
	}
	print(len(w.all))
}
```

| rounds | `kill(w, r-100)` | `remove(w.all, r-100)` in the loop |
|---|---|---|
| 100,000 | 7.1 MB | 1.9 MB |
| 1,600,000 | 66 MB | 2.0 MB |

It is also flat when `kill` stores something as well (`w.log = ""` before the `remove`). So it looks as if a function that stores nothing is never asked what it takes out.

**2. A struct of numbers only.** With `struct B { x, y: f64 }` the compiler makes B a value struct, so the map has a box for each. A loop that does nothing but this keeps them all, 5 MB after 100,000 rounds and 27 MB after 1,600,000:

```
for r in 0..n {
	w.all[r] = B { x: f64(r), y: 1.0 }
	if r>=100 { remove(w.all, r-100) }
}
```

With one more line that makes a text in each round it is flat. I think it is `Walk::replaces` in `src/own.rs`: what `remove` takes out counts there only if it is not a scalar, and the box is not seen. In a function that takes the arena of its caller the box is not freed either, there `Keep::outs` gets an empty shape for a value struct.

The numbers are for `build --release` on main 004810e; `run` grows by the same amount.

I did not make a change, as `own.rs` is closed until 1.1. Until then the way around is to write the `remove` in the loop itself. Should this go into the limits of `spec/memory.md`? I can send the sentence, or the repair for 1.1 with tests, as you like.

Cheers
