# own: a value of older data stays old under a name of the round

Hi Alex,
I was testing Fledge with small game-like programs and ran into a loop whose memory keeps growing, although its live data doesn't:

```
let x = w.b
w.a = x                      // `w.a = w.b` is flat
total += len("text "+str(i))
```

With the `let` in between, every temporary text stays until the loop ends. The same happens with `if let n = w.top { w.top = n.next }` and with the item of a `for x in`.

The reason is `Walk::old` in `src/own.rs`: it treats every variable declared in the round as a new value, so the loop is no longer a keep loop. `Walk::below` in the same file already follows a `let` and the item of a `for` back to where the value comes from, so I made `old` do the same, and also for names in patterns. A store of such a name already marks its type as shared (`aliases`), so nothing frees the value while the name is in use.

Peak memory of a release build after 1,600,000 rounds:

| | before | after |
|---|---|---|
| store through a `let` | 64.9 MB | 13.4 MB |
| list of 10 nodes, one replaced each round | 357.8 MB | 13.3 MB |

Two related cases are not fixed here: a function that stores a value which already exists (`fn aim(w: World, i: int) { w.a = w.all[i] }`) still stops the loop around it from freeing anything, and the box of a `T?` still stays. I'll open a separate issue for the second one.

Tests:
- `tests/ok/keep_named.fdg` covers named values whose place gets another value before or after the store, parts of them, patterns and nested loops.
- The last three tests in that file cover something that was there before: if I remove the arms for struct, array and enum literals from `aliases`, a program reads freed memory, but none of the existing `keep_*`, `links*`, `replaced*` and `memory` tests notices.
- `tests/memory/named_store.fdg` peaks at 13 MB, and at 324 MB without the change.

On Linux x64 I ran `PART=ok tests/run.sh` plus the memory, replaced, rounds, movefuzz, semantics, spec, fmt, lsp, repo, hot, emit_c, combos, threads and interp_lite scripts, all green. I haven't run the rest of the suite, or anything on macOS and Windows.

Cheers
