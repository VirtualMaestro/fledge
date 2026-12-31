# Loops that free: a swap, or an item that moves with `pop`, no longer stops the freeing of that type

branch: fix-swaps
base: main

Hi Alex,
a heap for a path search, a sort by hand, a shuffle, two buffers, and the usual quick way to take an item out of an array all move items like this:

```
let x = h[up]
h[up] = h[k]
h[k] = x
```

```
a[k] = a[len(a)-1]
pop(a)
```

For the loop, `h[up] = h[k]` gave the item a second place. So its type was shared, and nothing of this type was freed any more, neither here nor by any other store or `pop` of the loop.

But after these lines each value has one place, as before. `Swaps` in src/own.rs finds the two forms, only when the statements stand right after each other and the places are the same by text. Nothing on the way to a place may have the type of what is stored, so the first store can't change where the second one goes. Then

- the stores make no type shared;
- the stores of a swap free nothing, since nothing is replaced for good;
- `a[k] = a[len(a)-1]` frees what was at k, and the `pop` after it frees nothing, because the last item is at k now.

Also with `let last = len(a)-1` just before.

The second commit does the same for the other way to write it, which every `take` of a heap has:

```
let top = h[0]
let last = pop(h)
if len(h) > 0 { h[0] = last }
```

What `pop` or `remove` takes out has no place, and the one store gives it one. So that store makes no type shared either. One store in each branch of an `if` or `match` is fine; with a second store on the same way, or one in a loop, it is as before. If the x of a swap is stored once more after it, that store makes the type shared, as it does now.

Peak memory of tests/memory/swaps.fdg, 1,000,000 frames with a heap, the `pop` form and two buffers:

| | before | after |
|---|---|---|
| `build --release` | 120 MB | 2 MB |
| `fledge run` | 134 MB | 18 MB |

and of tests/memory/taken_items.fdg, with a heap and a pool:

| | before | after |
|---|---|---|
| `build --release` | 66 MB | 2 MB |
| `fledge run` | 81 MB | 18 MB |

One form keeps a little more than before: a function that pops an item, stores it once and also gives it back (`let x = pop(w.us)`, `w.cur = x`, `return x`). It keeps about 40 bytes more per call, exactly what the same function without the store keeps on main. #203 frees both.

In src/own.rs it conflicts by text with #203 and #206; I will bring them together when one of them is in.

I tested it with random programs that swap items, arrays, options and enums, and many lines that only look like a swap: 16,000 with `fledge run` and 2,000 release builds under ASan, and 16,000 and 1,000 more where `pop` moves items. All give the same as `--interpret`. New tests: swaps.fdg and taken_items.fdg, both in tests/ok and tests/memory.

Cheers
