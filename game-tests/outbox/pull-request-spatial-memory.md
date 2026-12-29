# packages/spatial: boxes that move leave nothing behind

branch: fix-spatial-memory

Hi Alex,

a game gives the indexes of `packages/spatial` new boxes in every frame. Four of them kept what a frame replaced: `sweep.update`, `bvh.rebuild`, `cells.put` and `rtree.put`/`erase`. A program with 60 boxes that move in all of them (`tests/rounds/moving_boxes.fdg`), peak memory of a release build:

| frames | main | here |
|---|---|---|
| 5,000 | 127 MB | 2.4 MB |
| 20,000 | 502 MB | 3.2 MB |

20,000 frames are about five and a half minutes. Each place stored a new list over an old one in data that lives long, which `spec/memory.md` names under "Limits". Now they fill the lists that they have:

- `sweep` keeps the list that it sorts (`_next`) and writes the items over the old ones.
- `bvh.rebuild` empties `nodes` and `kids` and fills them again.
- `cells` keeps the lists of cells that became empty for the next ones.
- `rtree` uses the lists and entries of removed nodes again.

What is left is 48 bytes for a box that is erased from `cells` and put in again: `remove` of a map entry leaves its value behind.

The answers are the same. I compared 1,600 random worlds (175,000 answers, with boxes that move, come and go) with a plain search, together with #95: no difference. #95 and this one merge without a conflict.

`tests/rounds.sh` can now try a package: a line `// package: NAME` puts its files beside the program. That change is the same one as in #107.

Cheers
