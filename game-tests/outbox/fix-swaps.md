# Loops that free: a swap of two places no longer stops the freeing of that type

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

Also with `let last = len(a)-1` just before. If x is stored once more after the swap, that store makes the type shared, as it does now.

Peak memory of tests/memory/swaps.fdg, 1,000,000 frames with a heap, the `pop` form and two buffers:

| | before | after |
|---|---|---|
| `build --release` | 120 MB | 2 MB |
| `fledge run` | 134 MB | 18 MB |

It stands on fix-same-array, so please take that one first; only the last commit is new.

I tested it with random programs that swap items, arrays, options and enums, and many lines that only look like a swap: 16,000 with `fledge run` and 2,000 release builds under ASan, all the same as `--interpret`. New tests: tests/ok/swaps.fdg and tests/memory/swaps.fdg.

It can wait for 1.1.

Cheers
