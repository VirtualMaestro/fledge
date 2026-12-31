# Loops that free: a new item given to a function that stores it only at times

branch: fix-given-arguments
base: main

Hi Alex,
an inventory has a function like this one:

```
fn give(b: Bag, x: Item) -> bool {
	for y in b.items {
		if y.id==x.id {
			y.count += x.count
			return true
		}
	}
	if len(b.items)>=b.cap { return false }
	push(b.items, x)
	return true
}
...
if !give(bag, item(frame)) { .. }
```

`push(b.items, x)` stores x as it is, so the loop has to give a value that is older than the loop. `item(frame)` is of the round. The body can't stand in the loop either (`splice` wants one `return`), so the loop freed nothing at all, not only the item. The same with free slots (`for k in 0..len(b.slots) { if b.slots[k]==none { b.slots[k] = x`, `return true } }`) and with `if full { b.items[k] = x } else { push(b.items, x) }`.

Now such a call goes to a copy of the function (`splice::give`). In the copy the argument counts as a variable that ends there: the store moves it to the arena of the loop (`own::moves_out`, the rule for a `let` that is there already). When the function does not store it, it goes with the round. This is done only when

- the argument is a new value, or a variable with one that nothing uses after the call;
- the function uses it no more after the store, stores it in one place on each way, and puts nothing into it. In a loop nothing but the `return` may come after the store in its block, no `break` or `continue`.

Only the parameters that are stored count as new in the copy. A variable is not given in an inline function (`map(ids, k => add(bag, x))`), which runs more than once.

A copy is made at most once for each function, and only if a call needs it. Calls with older values go to the function as it is. Hot reload, `build -g`, tracing and coverage are as before.

One more small thing: `b.items[x.id%4] = x` may read a number of x for the index now, also in the loop itself.

Peak memory of tests/memory/given_arguments.fdg, 1,000,000 frames:

| | before | after |
|---|---|---|
| `build --release` | 140 MB | 2 MB |
| `fledge run` | 189 MB | 17 MB |

I tested it with 10,000 random programs with `fledge run` and 1,100 release builds under ASan, all the same as `--interpret`: loops, early returns, slots, two arguments, arguments that are new, older or used again.

A function with a loop that frees on its own (`fn place(b: Bag, x: Item) -> int!` with a new `ok(k)` in each round) copies the item also when the caller's loop frees nothing. Such a program had up to half more at its peak than before, in a loop that kept everything anyway. New tests: tests/ok/given_arguments.fdg and tests/memory/given_arguments.fdg.

It can wait for 1.1.

Cheers
