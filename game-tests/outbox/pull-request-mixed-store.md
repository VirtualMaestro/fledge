# own: a literal may hold an older value next to one that a call makes

Hi Alex,

I looked for the reasons why my small game programs grow, and two of them are in how a keep loop looks at a stored value.

**1. A literal with an older part and a new part.** This is a very usual line in a game:

```
u.state = Chase(w.units[i%4], path(i))
w.order = Order { what: w.units[i%4], steps: path(i), by: "client "+str(i) }
```

Each part alone is fine (`Walk(path(i), 0)` and `Chase(w.units[i%4], [1, 2])` are flat), but together they are neither "kept as is" nor "made by a call". The loop is then no keep loop, so it frees nothing at all, also not the texts of the round.

**2. `c ? a : b` between two older values.** `w.aim = i%3==0 ? w.units[i%4] : w.units[1]` stops the loop from freeing in the same way, `w.aim = w.units[1]` does not.

Bytes kept per round, release build, Linux x64 (the second number is with one text of about 40 bytes made in the round):

| Store in the loop | before | after |
|---|---|---|
| `Chase(old, call())` | 88 / 128 | 0 / 0 |
| `Two { it: old, p: call() }` | 80 / 122 | 0 / 0 |
| `c ? old : old` | 0 / 40 | 0 / 0 |

`tests/memory/mixed_store.fdg` goes from 414 MB to 2 MB.

The change is only in `src/own.rs`. `tn_keep_made` can already leave a part where it is (you use that for `copy(grid)`), so the literal moves with the types of its older parts left out of the shape. Three conditions keep it safe:

- no part that moves may hold a type of an older part, else a new value of that type would stay behind in the round;
- the literal itself, or a literal in it, may not have such a type, for the same reason;
- the types of the older parts count as shared, so the loop never frees them: they have two places now.

If one of the first two does not hold, the loop frees nothing, as before. A `c ? old : new` also stays as it was, because the compiler can't know which of the two it gets.

Tests:
- `tests/ok/keep_mixed.fdg`: older parts in structs, enums, literals in literals, lists and maps, places that lose the older part before or after, and the two cases that are refused.
- I removed each of the conditions in turn (six small changes), and the test fails for every one of them under ASan.
- `tests/memory/mixed_store.fdg` for the memory.

On Linux x64 I ran `PART=ok tests/run.sh`, `tests/memory.sh --short`, and the replaced, rounds, movefuzz, semantics, spec, fmt, lsp, repo, hot, emit_c, combos, threads and interp_lite scripts, all green. Not the rest of the suite, and nothing on macOS or Windows. It merges cleanly with #6, which touches the same file.

Cheers
