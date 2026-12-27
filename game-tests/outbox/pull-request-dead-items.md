# own: targets, pools and dead items no longer grow the memory of a frame loop
branch: fix-dead-items

Hi Alex,
this is the part that #54 left open: items that leave an array, and functions that store a value which exists already. It also covers most of issue #3.

```
fn aim(u: Unit, t: Unit) { u.target = t }                     // 1
fn rest(g: Game) { push(g.pool, pop(g.units)) }               // 1
g.shots = filter(g.shots, s => s.left>0)                      // 2
for a in g.actors { a.next = x => x+1 }                       // 3
```

1. A function that stores what it got as it is was no function that may store into the arena of the caller. So one `aim` in a frame stopped all freeing in the loop, not only the 16 bytes of the box for `Unit?`. Now such a function counts, and the loop checks what it gives: `aim(u, g.units[k])` is fine, `aim(u, make(i))` is not, there the loop frees nothing as before. The value then has two places, so its type is shared. `pop` for such a store moves the item.
2. The shots that `filter` or a slice leaves out are freed. This needs that no other name or place has the old array, and I check that for the whole program: never stored elsewhere, and not in a variable, a parameter or a `for x in` while a function runs that filters one. Otherwise they stay as before.
3. A function value is made in the arena of the store, like other literals. A struct with a function in a field stopped the freeing before.

My simulation from #54 (2000 units, bullets, 60 frames a second), with `filter` for the dead bullets: 96 MB after 14400 frames with #54, 2.7 MB now, and it stays there. tests/memory/lent_values.fdg has targets, near units, a pool, shots and a log in one loop: about 1 GB before, 2 MB now.

I also found that #54 made one case slower. When a program keeps a lot and replaces values too, each freed value looked through the list of chunks to find its own: with 800 MB kept, 6 million values took 57 million steps, nearly each one a cache miss. Now each loop remembers the last chunk that matched. Freed blocks are used again, so most values lie in the same few chunks.

What still grows, so that you don't look for it:
- Moving the living items down by hand (`g.shots[n] = g.shots[i]`), and a new array that `push` fills with the living ones: the dead item stays. `filter`, `remove` and `g.shots[i] = pop(g.shots)` do not have this, and spec/memory.md says so now.
- Nodes that move between a free and a used list (`n.next = p.used`, the pool in issue #3): the box of the `Node?` stays.
- A replaced closure that captures something: its size is not known at the store.

`--hot`: a reload that gives an array a second name, or makes the first capturing function of a type in a struct, starts the program again. tests/hot.sh has both. The text of one reason changed ("gives other values a second place than before").

Your graph pass for a private root (tests/round_boxes) comes first where both would fit, so those programs come out as before.

Tests: tests/ok/lent_values.fdg has eighteen tests of what must stay as it was. Two generators, for programs that filter arrays while loops, calls and variables hold them and for functions that drop what the caller still holds, compare with `run --interpret`: more than 6500 programs on the last version, over 1100 of them under ASan, and no difference. A review found four real bugs before this was sent. All are fixed, and the generators find each of them now:
- `g.shots[0] = make(g)` where `make` filters g.shots.
- `let t = Shot { .. }`, `g.last = t` in a function that does nothing else was taken for a store of an existing value.
- An item of the caller that a called loop puts into an array it made was freed with that array, while the round of the caller could still hold it. It now goes to the list of the caller as a whole.
- The shape of a text key was on the stack when that list kept it.

What it costs: of 103 programs in bench/ and examples/ four change, the others are the same code: havlak, deltablue, bench/big and the flagship. In the flagship the loop that merges the partial results now frees its rounds. I don't trust the timer of my machine for a few percent, so if you measure one thing, please take that one.

Cheers
