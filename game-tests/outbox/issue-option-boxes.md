# memory: a store of a `T` into a `T?` field keeps 16 bytes in setters and object pools

Commit `3a66fcb`, Linux x64.

## What happens

Programs: [option_target.fdg](https://github.com/VirtualMaestro/fledge/blob/846dc9f9512b6c709d2d8231fcd9c988bb4177b9/game-tests/findings/option_target.fdg), [option_pool.fdg](https://github.com/VirtualMaestro/fledge/blob/846dc9f9512b6c709d2d8231fcd9c988bb4177b9/game-tests/findings/option_pool.fdg), and
[option_pool_flat.fdg](https://github.com/VirtualMaestro/fledge/blob/846dc9f9512b6c709d2d8231fcd9c988bb4177b9/game-tests/findings/option_pool_flat.fdg), which does the same as the pool and is flat.

```
fn aim(u: Unit, t: Unit) {
	u.target = t                             // target: Unit?
}
```

```
if let n = p.free {                          // an object pool: a node goes from one list to the other
	p.free = n.next
	n.next = p.used
	p.used = n
}
```

Neither program makes an object, a text or an array after its start. Build them with `fledge build --release`:

| Rounds | `option_target` | `option_pool` | `option_pool_flat` |
|---|---|---|---|
| 100 000 | 13.4 MB | 13.7 MB | 13.5 MB |
| 400 000 | 13.5 MB | 15.8 MB | 13.5 MB |
| 1 600 000 | 26.9 MB | 51.8 MB | 13.5 MB |
| 6 400 000 | 100.8 MB | 197.8 MB | 13.4 MB |

Expected: flat. Got: 16 bytes for each store, so 16 a round for `option_target` and 32 for `option_pool`, which moves a node
there and back. A game that moves 1000 objects a frame at 60 frames a second would keep about 3.5 GB an hour (computed).

`option_pool` also grows under `fledge run` (29.5 MB at 400 000 rounds, 65.3 MB at 1 600 000) and `--interpret` (21.0 and
57.4 MB). The output is right in all modes, and ASan and UBSan are clean for the pool.

## Likely cause

A `Unit?` that holds a value is a box of 16 bytes (`tn_some`, src/runtime.c). A store of a `Unit` makes a new one, and the
round does not free it:

- in a loop, because the value comes from a variable of the round (`if let n = ..`). The
  pull request "own: a value of older data stays old under a name of the round" does not help here: with it `option_pool` still
  has 50.8 MB at 1 600 000 rounds.
  `w.goal = w.all[i%4]` directly in the loop is flat, `let x = w.all[i%4]`, `w.goal = x` is not;
- in a function, because it stores a value that already exists (rule 1 of "For the compiler" in spec/memory.md).

For `option_pool`, `FLEDGE_LINEAR=2` prints "not Node: all that could be freed goes with its block". Types with that proof
have the box inside the struct and need no new one, so a proof that also covers nodes that are only moved would help.

## Question

Is this meant to stay for 1.0 as a limit, or should the box go with the round? The text for "Limits" is below in case it stays.

## Is it a known limit?

Not found. `spec/memory.md` does not say that such a store takes memory, and tests/growth_known.txt has no such case. The
limit on linked structures (awfy Towers) is about old nodes that stay when an array is replaced; here there are no old
nodes. The general sentence "a call to a function that keeps what it gets in other ways .. frees nothing per round" does
cover `aim`, but nothing tells the reader that `aim` makes something.

If it stays for 1.0, this could go to "Limits":

> - A store of a `T` into a place of type `T?` makes a box of 16 bytes. When the value comes from a variable of the round
>   (`if let n = p.free { p.used = n }`) or the store is in a function (`fn aim(u: Unit, t: Unit) { u.target = t }`), the box
>   stays until the loop ends. Store a `T?` that is already there: `let top = p.free`, `if let n = top { .. p.used = top }`,
>   or let the function take a `T?`.

Both ways around were measured and are flat; for the function the caller has to keep the `T?` values too, for example in
an array `[Unit?]`.
