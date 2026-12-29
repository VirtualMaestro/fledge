# A map store writes a value struct over the one that is there

branch: fix-map-store

Hi Alex,

`w.pos[k] += w.vel[k]*dt` with value structs in a map made a new box for the value in each store and left the old one, also in a loop that frees its rounds. It is the usual way to move things by id, and it grows for as long as the game runs. Peak memory of 100 objects that move in 10,000 frames:

| | main | here |
|---|---|---|
| `build --release` | 25 MB | 1.9 MB |
| `run` | 40 MB | 17 MB |

and of `tests/rounds/map_values.fdg`, with value enums and texts as keys too:

| rounds | main | here |
|---|---|---|
| 40,000 | 44 MB | 1.9 MB |
| 160,000 | 165 MB | 1.9 MB |

Nobody else can hold such a box, as everything that reads a value struct copies it. So a store under a key that is there now writes into its box (`tn_map_put_box`), as a store into an array item does. A new key gets a box in the same arena as before.

This is only true since copies of a map have boxes of their own, so the branch stands on the one of "Copies of a map hold their own value structs" and contains its commit. Please take that one first.

- Tests: "a map store changes only that map" in `tests/ok/value_mutable.fdg`, and the rounds test above, which grows on main.
- One result of `run` changes: with `m[1].x = f(m)`, where `f` stores into `m[1]`, the `0.5` that `f` gives was lost in `run` and not in `build --release`. Now both keep it, as for arrays.
- A map with u128 or i128 values still leaves a box for each store, and so does the interpreter.

It changes the runtime after your date for that. If you would rather have it after 1.0, let it lie.

Cheers
