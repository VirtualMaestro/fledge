# own: a function with loops frees what it replaces in the data of its caller
branch: fix-step-frees

Hi Alex,
thanks for merging #50 and #51. This is the last and the largest of the memory fixes, and I think you want to see it before the freeze. The usual shape of a game grows in memory at every frame:

```
fn think(g: Game, u: Unit, tick: int) {
	if (u.id+tick)%2==0 { u.path = [tick, u.id] }
}

fn step(g: Game, tick: int) {
	for u in g.units { think(g, u, tick) }
}

fn main() {
	...
	for tick in 0..frames { step(g, tick) }
}
```

Each `u.path` that is replaced stays until the program ends. I wrote a small simulation of 2000 units with paths, targets and bullets, in plain code as an agent would write it. It takes about 120 KB more with each frame, 7 MB a second at 60 frames. And four units whose paths have 3000 numbers take 4.7 GB after 100000 frames; with this change 2 MB.

There was no single cause, but five:

1. A function that has a loop of its own, or that calls another one which stores, never got the leave of the caller to free what it replaces. So `step` freed nothing, even with `for u in g.units { u.path = [tick, 1] }` directly in it.
2. A loop that calls such a function freed nothing of its own.
3. `let p: [int] = []`, filled and then stored, was only recognised directly in the body of the function, not in an `if` or a loop, and not when the store is on a condition.
4. The result of a function `-> [int]` that also gets data with an `[int]` in it counted as "maybe old", also when each `return` gives a new array.
5. `g.shots = filter(g.shots, f)` and `g.shots[n] = g.shots[i]` in a function store a value that exists already. That stopped all freeing in the loop of the caller, of all other types too.

What changed:
- The leave of the caller (`ksd`) goes on through functions with loops and through functions that call others, but not where the calls go round in a circle.
- What was in the data before the call may still be held by the round of the caller, so it is freed at the caller's next round. What the loop of the function made itself in this call is freed at its own next round. The runtime tells them apart by the address (`lets` in `tn_side`).
- A variable whose value has no other name and is not used after the store moves like the result of a call.
- An item that moves inside its own array may stay where it is. Its type is then shared: items of this type are not freed, everything else is.

`--hot`: running loops now rely on two more things of a function, so a reload that changes them starts the program again: it moves items inside their arrays where it did not before, or may give back older values. I changed one line of tests/hot.sh for this. `let x = node(i)`, `push(all, x)` is safe now and reloads, so the test that expects a restart uses `push(all, all[0])` instead, and there is a new one for moved items.

What still grows, so that you don't look for it:
- Items that leave an array which is compacted or filtered in place: a dead bullet itself stays (what it points to is freed when replaced). In my simulation that is about 6 KB a frame, all that is left of the 120. I would like to look at `filter` and at `g.shots[i] = pop(g.shots)` next, as a separate change.
- `let l: [Unit] = []`, `push(l, u)` for the units that stay, `g.units = l`: 20 bytes per unit and frame. `filter` does not have this.
- `parallel for` with arrays stored in its items, as the spec says.

Tests: tests/memory/step_loops.fdg takes 263 MB on main and 2 MB now. tests/ok/step_frees.fdg checks that what the round still holds stays as it was: eleven tests, also with large arrays, recursion and early return. I also wrote a generator for programs with a frame loop and functions with loops, which compares with `run --interpret`: 11000 programs with `run`, and 300 of the C under ASan, no difference. It did not find everything: a review of the code found one more case, a function that got the leave for a type it had not reported, and that one is in the tests now. spec/memory.md and spec/hot.md are updated, SPEC.md is not touched.

What it costs: 43 of 99 programs in bench/ come out byte for byte the same, all together the binaries grow by 2.6 %, hello stays at 19 KB. Loops that now free do that work for each value they replace. bench/big takes 163 MB at most instead of 301. The one case that gets nothing for the work is `push(names, r.key)` with a JSON reader, when every key is kept (bench/intern/json_keys.fdg): the reader now frees its old key, so the list gets a copy. If you measure one thing, please take that one.

Cheers
