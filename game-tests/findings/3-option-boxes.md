# Issue draft 3: each store of a `T` into a `T?` field keeps 16 bytes in object pools and setters

Commit `3a66fcb`, Linux x64. Programs: [option_target.fdg](option_target.fdg), [option_pool.fdg](option_pool.fdg), and
[option_pool_flat.fdg](option_pool_flat.fdg), which does the same and is flat.

**Note on the numbers:** they were measured from Python, which shows no program smaller than about 13 MB. Everything flat at 13 MB
here takes 1.8 MB; measured again with `peak.c`, the flat rows stay flat. Larger numbers are right.

## What happens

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
| 100 000 | 4.8 MB | 5.8 MB | 1.8 MB |
| 400 000 | 8.8 MB | 15.8 MB | 1.8 MB |
| 1 600 000 | 26.8 MB | 51.8 MB | 1.8 MB |
| 6 400 000 | 100.8 MB | 197.8 MB | 1.9 MB |

Expected: flat. Got: 16 bytes for each store, so 16 a round for `option_target` and 32 for `option_pool`, which moves a node
there and back. A game that moves 1000 objects a frame at 60 frames a second would keep about 3.5 GB an hour (computed).

`option_pool` also grows under `fledge run` (29.5 MB at 400 000 rounds, 65.3 MB at 1 600 000) and `--interpret` (21.0 and
57.4 MB). The output is right in all modes, and ASan and UBSan are clean for the pool.

## Likely cause

A `Unit?` that holds a value is a box of 16 bytes (`tn_some`, src/runtime.c). A store of a `Unit` makes a new one, and the
round does not free it:

- in a loop, because the value comes from a variable of the round (`if let n = ..`), as in [draft 1](1-let-store.md). The fix
  of draft 1 does not help here: with it `option_pool` still has 50.8 MB at 1 600 000 rounds.
  `w.goal = w.all[i%4]` directly in the loop is flat, `let x = w.all[i%4]`, `w.goal = x` is not;
- in a function, because it stores a value that already exists (rule 1 of "For the compiler" in spec/memory.md).

For `option_pool`, `FLEDGE_LINEAR=2` prints "not Node: all that could be freed goes with its block". Types with that proof
have the box inside the struct and need no new one, so a proof that also covers nodes that are only moved would help.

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
