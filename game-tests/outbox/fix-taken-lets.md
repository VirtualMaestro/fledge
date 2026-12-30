# A new array or map is never freed when `pop` or `remove` took something out of it before it was stored

branch: fix-taken-lets
base: main

Hi Alex,
A unit that gets a new path each frame, without the last step:

```
let p = path(i)
pop(p)
u.path = p
```

Without the `pop` the loop frees the old path. With it nothing is freed, neither the path nor anything else of its type, because `only_used` in own.rs does not know `pop` and `remove`. A `push`, `insert`, `sort` or `p[0] = 1` in the same place is fine. The same for `remove(m, key)` of a map, and in a function that a loop calls.

Release build, bytes that stay per round (`fledge run` gives the same):

| what stands between the `let` and the store | before | after |
|---|---|---|
| `pop(p)`, `[int]` of 200 | 783 | 0 |
| `remove(names, 0)`, `[str]` of 40 | 1,053 | 0 |

`tests/memory/taken_lets.fdg` has a peak of 841 MB before and 2 MB now.

Now `only_used` takes `pop` and `remove` when what they give is a number or a text, or when they stand as a statement, so that what goes out has no name. `let u = pop(units)` stays as it was, because u is a second name. I added a line to spec/memory.md.

**Tests.** `tests/ok/taken_lets.fdg` and `tests/memory/taken_lets.fdg`, both clean under ASan. I also ran 4,000 random programs that take things out of new arrays, maps and structs before and after the store, keep the texts elsewhere, and do it in functions too. Each printed the same as with `--interpret`. 60 of them ran under ASan without an error.

This one changes what a loop may free, so if you want only small repairs now, it can wait for 1.1.

Cheers
