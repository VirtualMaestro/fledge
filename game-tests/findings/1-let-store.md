# Issue draft 1: a store through a variable of the round keeps every temporary text of the loop

Commit `3a66fcb`, Linux x64. Programs: [let_store.fdg](let_store.fdg) (smallest),
[let_store_queue.fdg](let_store_queue.fdg) (as found, a list of 10 nodes).

**Note on the numbers:** they were measured from Python, which shows no program smaller than about 13 MB. Everything flat at 13 MB
here takes 1.8 MB; measured again with `peak.c`, the flat rows stay flat. Larger numbers are right.

## What happens

```
for i in 0..n {
	let x = w.b
	w.a = x                                  // `w.a = w.b` is flat
	total += len("text "+str(i+1000000)+" of a frame of the game")
}
```

`Item` is a struct with an array in it, so it is a reference. The live data is two items in every round.

```
fledge build --release let_store.fdg -o let_store
/usr/bin/time -v ./let_store 1600000
```

| Rounds | `let_store`, peak | `let_store_queue`, peak |
|---|---|---|
| 100 000 | 6.8 MB | 25.8 MB |
| 400 000 | 18.9 MB | 91.8 MB |
| 1 600 000 | 64.9 MB | 357.8 MB |

Expected: the same peak for each number of rounds. Got: 40 bytes a round in the first program (its text), about 230 in
the second (the text of `show` and the buffers it outgrew). The output is right in all modes. ASan and UBSan are clean.

## What makes it grow

Release build, peak at 400 000 and 1 600 000 rounds. The rest of the loop is the same each time.

| Store in the round | MB |
|---|---|
| `w.a = w.b` | 13.4 / 13.4 |
| `w.a = w.all[i%3]` | 13.5 / 13.4 |
| `x = w.b`, `w.a = x`, with `var x` before the loop | 13.4 / 13.4 |
| `let x = w.b`, `w.a = x` | 18.9 / 64.8 |
| `let x = w.all[i%3]`, `w.a = x` | 18.8 / 64.8 |
| `for x in w.all { if .. { w.a = x } }` | 18.8 / 64.9 |
| `let x = w.by[1]` (a map), `w.a = x` | 18.8 / 64.8 |
| `let x = w.b`, `push(w.all, x)`, `pop(w.all)` | 18.9 / 64.9 |
| `aim(w, i)`, where `aim` does `w.a = w.all[i%3]`, with or without a `let` | 18.8 / 64.8 |

`fledge run` grows in the same cases (39 / 103 MB) and is flat in the others (16 / 16 MB). `--interpret` grows in all of
these cases, also with the direct store; spec/memory.md says that its loops need not be flat.

Linked structures are not the cause. In the queue the nodes are freed (`tn_own_del` is in the C code), and without the
text the program is flat. `FLEDGE_TEST_NO_LINEAR=1` and `FLEDGE_TEST_NO_LINKS=1` do not make either program flat.

## Likely cause

The C code of the loop has no `tn_release` per round: it is no keep loop. `Walk::old` (src/own.rs:1486) says that a
variable is old only when it is declared outside the loop:

```
EK::Var(_, id) => !self.decl.get(id).is_some_and(|d| d.contains(&l)),
```

So `x` is not old, although its value `w.b` is. `keepable` then fails and `plan_in` takes the keep away from the loop.
`Walk::below` in the same file, for `return`, already follows a `let` and the item of a `for` to where the value comes from.

**Tried:** branch `fix-let-store` does the same in `old`, and for names of patterns. All rows of the table that stand in the loop
itself become flat, and so do both programs: 13.4 MB for `let_store` and 13.3 MB for `let_store_queue` at 1 600 000 rounds.
The branch has tests for what could go wrong, a named value whose place gets another one. The case of `aim` goes another way
(`param_keepers`, rule 1 in "For the compiler") and still grows.

## Is it a known limit?

Not as written. `tests/growth_known.txt` has only "map of a field by a function". "Limits" in spec/memory.md speaks of
values stored again only for *replaced values*, and "Keep loops" says "a value read from older data is old enough
already", which does not hold through a `let`. The nearest text is the general "A loop that stores anything else into
older data frees nothing per round".

If the fix does not go into 1.0, this could go to "Limits":

> - A loop that stores a struct, array or enum which it read from older data into a variable of the round first
>   (`let x = w.b`, then `w.a = x`; `if let n = w.top { w.top = n.next }`; the item of a `for x in`) frees nothing per round,
>   so each text made in the loop stays. Store it directly (`w.a = w.b`), declare the variable before the loop, or make
>   the texts in a function that returns a number.

All three ways around were measured and are flat, the last one for the queue too (13.7 / 13.8 MB).
