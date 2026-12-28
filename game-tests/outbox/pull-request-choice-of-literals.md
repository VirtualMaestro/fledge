# own: a choice between literals no longer stops a frame loop from freeing
branch: fix-mixed-branches

Hi Alex,
I ran my six small game programs again on the fresh main, and one line stopped all freeing in one of them:

```
a.state = dist(a.at, t.at)<=1 ? Idle(3) : Chase(t, p[1..])
```

`Chase(t, p[1..])` alone is fine: `t` was there before and stays, the new path moves. With `? :` around it the loop did not look into the two sides, called the value neither old nor new, and freed nothing in the round, also not the garbage of the other lines. As `if`/`else` the same program is flat.

Now `Walk::mixed` looks into each arm of `? :`, `??` and `match` with the same rule as before: a part is new, or it was there before the round, and no new part may hold the type of an older one. `c ? a.state : Chase(t, path(i))` still counts as neither, since a State would be both.

Peak memory, release build:

| program | main | here |
|---|---|---|
| tests/memory/mixed_store.fdg, with one loop more for this | 67 MB | 2 MB |
| ai_states (4 units with paths and targets), 100 000 frames | 17 MB | 5 MB |
| the same, 400 000 frames | 60 MB | 15 MB |
| the same, 1 600 000 frames | 230 MB | 48 MB |

ai_states still grows by 34 bytes a frame. That is the rule about two places in spec/memory.md: `a.last = old` and `Walk(p, i+1)` store something that is there already. Without these two lines it stays at 2 MB.

Tests: five new ones in tests/ok/keep_mixed.fdg. A new generator makes states with parts of two ages, chosen by `? :`, `match` and `??`, and compares `run`, the release build and FLEDGE_SPLICE=all with `run --interpret`, some of them under ASan: no difference. I also put two mistakes into the new code on purpose, and the tests find both.

Cheers
