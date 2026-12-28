# regions: a frame loop that can't free its rounds still frees what its other statements make
branch: free-parts

Hi Alex,
When a loop has one store or call that own.rs can't plan, it frees nothing until it ends. That is right for what this statement keeps, but it also holds everything that the other statements make. In my game programs this was most of the growth: a cache that gives what it stores, and next to it a line such as

```
sum = (sum*31+len(report(s)))%1000003
```

which leaves the names, the array and the joined text of `report` behind in each frame.

src/regions.rs has a second pass now, `free_parts`. In such a loop it looks for statements in a row that keep nothing (`Facts::cleans`) and whose variables no later statement uses, and puts them into a loop of one round, as your regions of calls do. The backends treat it like any other loop that cleans, so there is no new code in them or in the runtime. The same happens in functions that such a loop calls and that leave their garbage to it. Loops that free their rounds already stay as they are.

Peak memory, release build:

| program | main | here |
|---|---|---|
| tests/memory/free_parts.fdg | 603 MB | 2 MB |
| inventory_undo (bags in bags, an undo stack), 100 000 frames | 34 MB | 6 MB |
| the same, 1 600 000 frames | 520 MB | 69 MB |
| crafting (recipes, orders, a cache of plans), 100 000 frames | 56 MB | 20 MB |
| the same, 1 600 000 frames | 873 MB | 287 MB |

What a part may not have: `return`, `break` or `continue` of the loop, a value with a handle, a `ptr` or an `objc.id` in it, parallel code, or a direct call of C. All of these may count on something that lives until the round ends. Not under `--interpret`, `--hot` and in debug builds.

What it costs: of 105 programs in bench/ and examples/ one comes out different, deltablue, where a closure is now freed in each round: 1.5 % more instructions. For a loop of 3000 statements that frees nothing, `build` takes 0.20 s instead of 0.16 s.

With FLEDGE_SPLICE=all the pass works in every loop, not only where it helps, so tools/movefuzz.py tries it too. That gave 1480 programs and no difference; 360 programs of my own generators, 94 of them under ASan, gave none either. A separate review tried to break it with option values, matches with `break` and `continue`, lazy `split`, globals, closures and keep loops around the parts, without success.

Tests: tests/memory/free_parts.fdg, and tests/ok/free_parts.fdg for what must stay: variables that a later statement uses, numbers and keys put into older data, `break`, `continue`, `return` and errors.

Cheers
