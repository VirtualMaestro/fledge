## What was wrong

A loop that takes a struct, array or enum out of older data under a name, and stores it there again, freed nothing per round:

```
let x = w.b
w.a = x                      // `w.a = w.b` was flat
total += len("text "+str(i))
```

So every text of a frame stayed until the loop ended. The same happened with `if let n = w.top { w.top = n.next }` and with
the item of a `for x in`. `Walk::old` took each variable declared in the round for a new value.

## What changes

`Walk::old` follows a `let`, a name of a pattern and the item of a `for` to where the value comes from. `Walk::below` in the
same file already does this for `return`. A store of such a name already marks its type as shared (`aliases`), so nothing
frees the value while the name is in use.

| Release build, 1 600 000 rounds | before | after |
|---|---|---|
| swap or store through a `let` | 64.9 MB | 13.4 MB |
| list of 10 nodes, one replaced each round | 357.8 MB | 13.3 MB |

## Not solved

- A function that stores a value that already exists (`fn aim(w: World, i: int) { w.a = w.all[i] }`) still makes the loop
  around it free nothing (`param_keepers`).
- The box of a `T?` that an object pool makes at each move stays, 16 bytes each.

## Tests

- `tests/ok/keep_named.fdg`: named values whose place gets another value before or after the store, parts of them, patterns,
  nested loops, and parts of older data in struct, enum and array literals. The last three also close a gap from before this
  change: with the arms for literals taken out of `aliases` a program reads freed data, and the 28 tests of keep loops
  that were there (keep_*, links*, replaced*, memory) did not see it under ASan.
- `tests/memory/named_store.fdg`: 13 MB; 324 MB (release) and 414 MB (fast build) without the change. The limit is 100 MB.
- Run on Linux x64, all passed: `PART=ok tests/run.sh`, and memory, replaced, rounds, movefuzz, semantics, spec, fmt, lsp,
  repo, hot, emit_c, combos, threads, interp_lite. The rest of `tests/run.sh`, macOS and Windows were not run here.
