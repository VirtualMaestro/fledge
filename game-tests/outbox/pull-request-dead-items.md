# own: dead items, and targets in functions with loops, no longer grow the memory of a frame loop
branch: fix-dead-items

Hi Alex,
I saw src/splice.rs in main. I had worked on the same gap from the other side, and the two fit together, so this is now what splice leaves over, plus the items that leave an array.

```
fn step(g: Game, i: int) {
	for u in g.units { u.target = g.units[(u.id+i)%10] }      // 1
	g.shots = filter(g.shots, s => s.left>0)                  // 2
	for a in g.actors { a.next = x => x+1 }                   // 3
}
```

1. When a function has a loop that frees its own rounds, its body can't go into the loop of the caller, so one store of an existing value in it still stops all freeing there. Now such a function can stay a call, and the loop checks what it gives: `step(g, i)` with data from before the round is fine, `add(g, Unit { .. })` is not. Splice comes first, wherever it can; this takes only the calls that stay. The value then has two places, so its type is shared. `pop` for such a store moves the item.
2. The shots that `filter` or a slice leaves out are freed. This needs that no other name or place has the old array, and I check that for the whole program: never stored elsewhere, and not in a variable, a parameter or a `for x in` while a function runs that filters one. Otherwise they stay as before.
3. A function value is made in the arena of the store, like other literals. A struct with a function in a field stopped the freeing before.

Bytes that stay after each frame, with ten units and one new shot a frame:

| in `step` | main | here |
|---|---|---|
| `for u in g.units { u.target = g.units[k] }` | 160 | 0 |
| the same and `u.path = [i, 1]` | 410 | 0 |
| `g.units[k] = unit(k)` | 160 | 0 |
| `g.shots = filter(..)`, `g.shots[1..]`, `g.shots[k] = pop(g.shots)` | 70 | 0 |
| `add(g, unit(k))` in `step`, then `g.units = g.units[1..]` | 410 | 0 |

My simulation from #54 (2000 units, bullets, 60 frames a second), with `filter` for the dead bullets: 96 MB after 14400 frames on main, 2.7 MB here, and it stays there. tests/memory/lent_values.fdg has targets, near units, a pool, shots, a log and one `add` for splice in one loop: 440 MB on main, 2 MB here.

I also found that #54 made one case slower. When a program keeps a lot and replaces values too, each freed value looked through the list of chunks to find its own: with 800 MB kept, 6 million values took 57 million steps, nearly each one a cache miss. Now each loop remembers the last chunk that matched. Freed blocks are used again, so most values lie in the same few chunks.

What still grows, so that you don't look for it:
- Moving the living items down by hand (`g.shots[n] = g.shots[i]`), and a new array that `push` fills with the living ones: the dead item stays. `filter`, `remove` and `g.shots[i] = pop(g.shots)` do not have this, and spec/memory.md says so now.
- A replaced closure that captures something: its size is not known at the store.

In src/splice.rs only the choice changed: a function that can stay a call no longer keeps the other bodies out of the loop. tests/memory/moved_items.fdg stays at 2 MB.

`--hot`: a reload that gives an array a second name, or makes the first capturing function of a type in a struct, starts the program again. tests/hot.sh has both. The text of one reason changed ("gives other values a second place than before").

Your graph pass for a private root (tests/round_boxes) comes first where both would fit, so those programs come out as before.

Tests: tests/ok/lent_values.fdg has eighteen tests of what must stay as it was. Two generators, for programs that filter arrays while loops, calls and variables hold them and for functions that drop what the caller still holds, compare with `run --interpret`: 2800 programs on this version, 400 of them under ASan, half of them with FLEDGE_SPLICE=all, and 8000 before I merged main: no difference. tools/movefuzz.py ran 6200 programs without one too, half of them with FLEDGE_SPLICE=all. A review found four real bugs before this was sent. All are fixed, and the generators find each of them now:
- `g.shots[0] = make(g)` where `make` filters g.shots.
- `let t = Shot { .. }`, `g.last = t` in a function that does nothing else was taken for a store of an existing value.
- An item of the caller that a called loop puts into an array it made was freed with that array, while the round of the caller could still hold it. It now goes to the list of the caller as a whole.
- The shape of a text key was on the stack when that list kept it.

What it costs: of 103 programs in bench/ and examples/ three change, the others are the same code: havlak, bench/big and the flagship. In the flagship the loop that merges the partial results now frees its rounds. I don't trust the timer of my machine for a few percent, so if you measure one thing, please take that one.

Cheers
