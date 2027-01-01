branch: fix-made-by-calls
base: main
kind: pr (draft)

# A list that a function read or filled before the loop stores it is freed when it is replaced

Hi Alex,

a loop that makes a list, gives it to a function and then stores it keeps every list that it ever made:

```
fn total(a: [int]) -> int { .. }   // only reads

for i in 0..n {
	let near = [i, i%7, 3]
	g.tick += total(near)
	g.near = near
}
```

Without the call to `total` this is flat. With it the whole loop frees nothing, so everything else that the round makes stays as well. It doesn't matter what the function does: one that only reads, sorts or fills the list has the same effect. That is how a game step is usually written: collect the units, `sort_by_distance(near, u)`, store.

The reason is `only_used` in own.rs. It asks that no function gets the value, as a function could keep it. Now it looks into the function (`gives_back`): the function may read the value, change it, sort it, take items out and put new values in. It may not store it or a part of it elsewhere, give an item in it a second place, or give it back. Then the value still has no other name after the call, and the store moves it as before. Functions that call themselves or each other are fine, and each answer is kept, so the check is done once per function.

There is a second part in the runtime: when a map moves to the older data, its table was filled one entry at a time and grew on the way. The tables that it outgrew stayed, about 1 KB per round for a map with 20 entries (`g.near = around(i)`). Now it gets one table of the right size.

With `--hot`, an edit after which a function keeps what it gets starts the program again, like the other things that running loops rely on. Only where a loop that runs does rely on it: an edit of `frame(g: Game)` still reloads as before.

Peak memory:

| | before | after |
|---|---|---|
| tests/memory/lent_before_store.fdg, `fledge run` | 814 MB | 18 MB |
| the same, `--release` | 752 MB | 2 MB |
| tests/memory/moved_map_of_call.fdg, `fledge run` | 354 MB | 17 MB |
| the same, `--release` | 339 MB | 2 MB |

The danger here is to free something that is still used, so most of the testing went there. tests/ok/lent_before_store.fdg has functions that do keep the list, an item or a part of one. I also compared some 4,000 random programs with such functions, in `run`, `--interpret` and `--release`, with what main prints. No difference.

What is left: a map with more than four entries that a function fills still keeps the tables it outgrows. That is a different place, and #210 repairs it.

This touches the same lines in own.rs and hot.rs as #203, #206 and #211. Whichever goes in later I will merge and test again.

Cheers
