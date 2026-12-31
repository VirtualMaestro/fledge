# Loops that free: a function that makes an item, stores it and gives it back

branch: fix-added-items
base: main

Hi Alex,
almost every game has functions like these, a spawn, a timer, a cache of loaded files:

```
fn spawn_at(w: World, x: int) -> Unit {
	let u = unit(x)
	push(w.units, u)
	return u
}
...
let u = spawn_at(w, x)
u.name = "boss"
```

A loop that called one kept all that it made, not only the unit. The `return` was a use of u that `born_let` did not know, so the function could not make u in the caller's arena. And the caller could not know how old the result is.

After the store u is a part of the data of w, as in `return w.units[len(w.units)-1]`. So:

- `born_let` lets a `return u` stand after the store in the same block;
- for `Find` such a function gives back what is in the data of w (`Older::stored`). All the rest is as in fix-found-values: the caller may read it, change it and store it again, which makes the type shared.

`w.by_id[id] = u` and `w.cache[key] = u` are fine too now, with a number or a text as key. Before, `born_let` left out every store into a map.

A function that stores it only at times and returns it in both cases is not one of these.

Peak memory of tests/memory/added_items.fdg, 1,000,000 frames with a unit, a timer, a map by id and a cache by name:

| | before | after |
|---|---|---|
| `build --release` | 283 MB | 2 MB |
| `fledge run` | 376 MB | 18 MB |

It stands on #203 (fix-found-values), so please take that one first; only the last two commits are new.

I tested it with random programs that make an item, store it in one of many places and use what they get back: 24,000 with `fledge run` and 4,000 release builds under ASan, all the same as `--interpret`. New tests: tests/ok/added_items.fdg and tests/memory/added_items.fdg.

It can wait for 1.1.

Cheers
