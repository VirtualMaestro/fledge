# navigation: `sight` is the same both ways, and `best` finds the cheapest plan with long links

branch: fix-grid-sight

Hi Alex,

Two small faults in `packages/navigation`, found by comparing it with slow, exact searches on random grids.

**`sight` missed free lines, and it depended on the direction.** The step along the line was chosen from a rounded error, so the cells it looked at were not always the ones the line goes through. The smallest case is

```
111
#11
111
```

Between cell 5 (right, middle row) and cell 6 (left, bottom row) the line never comes near the blocked cell. `sight(g, 6, 5)` was true, `sight(g, 5, 6)` was false. Of about 28,000 free lines on random grids, 1,587 were seen from one end only and 801 from neither. It was never wrong the other way: no line through a blocked cell was called free.

Now it takes the side of the cell that the line really crosses, still with whole numbers only, and a corner still needs both cells beside it. That is what the comment already promised. `free_path` and `pull` use `sight`, so their ways get a little shorter in most cases and have 3 to 9 % fewer turns. Theta* is not exact, so a few ways get slightly longer: in the existing test "any direction" one goes from 62 to 63, and I changed the expected value there.

**`agents.best` could give a plan that is not the cheapest.** When two agents would change places, one of them is told not to make that step at that tick. This also closed a link between the same two cells, even one that takes two ticks or more. On such a link an agent is in no cell and meets nobody, which is what `meeting` says too. With two cells, a link of cost 30 and 2 ticks between them, and two agents that change places, `best` gave 50 instead of 40, and `in_turn` found no way for the second agent. Now the rule holds only for links of one tick.

I checked the rest of `navigation`, `regions`, `repair` and `agents` the same way: about 7,800 grids and 3,000 plans, and found nothing else wrong. `best` still gives none in some cases when waiting is free, because it reaches `tries`, as its comment says.

Both new tests fail on main and pass in `run`, `--interpret` and `--release`.

Cheers
