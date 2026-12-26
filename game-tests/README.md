# Game programs as tests

Written from outside to find programs on which Fledge is wrong or keeps memory. Commit `3a66fcb`, Linux x64, clang 18.
The compiler and the runtime are not changed on this branch; a fix for finding 1 is on `fix-let-store`.

## Findings

Drafts of issues, not sent. Each has its smallest programs next to it.

| Draft | In short | Known limit? |
|---|---|---|
| [1](findings/1-let-store.md) | `let x = w.b`, `w.a = x` in a loop keeps every text of the loop; `w.a = w.b` does not | not written down |
| [2](findings/2-http-libcurl.md) | `https_proxy` in the environment makes `http.get` in a handler hold the thread | blocking: yes; that a proxy variable does it, also for `no_proxy` hosts: no |
| [3](findings/3-option-boxes.md) | `u.target = t` in a function, and object pools, keep 16 bytes a store | not written down |
| [4](findings/4-spec-gaps.md) | six questions about built-ins that the spec does not answer | gaps of the spec |

## Programs

`python3 check.py ../target/release/fledge` checks them all in about 12 s: the same output from `--interpret`, `run` and
release, ASan and UBSan, and the peak at 100 000, 400 000 and 1 600 000 frames.

All six give the same output in every mode and are clean under ASan and UBSan. All six grow. Each prints `most` (or
`live and spare`), the largest number of live objects: it stays small, so the growth is not data of the program.

| Program | What is in it | MB at 100 000 / 400 000 / 1 600 000 | Bytes a frame |
|---|---|---|---|
| ai_states | states in an enum with paths and targets in them | 16.9 / 58.8 / 224.9 | 145 |
| crafting | recipes of recipes, orders, a cache of plans | 55.2 / 214.8 / 853.5 | 558 |
| effects_revive | effects on units, death, revival | 44.9 / 172.8 / 683.0 | 446 |
| inventory_undo | bags in bags, an undo stack of commands | 33.4 / 128.5 / 508.6 | 332 |
| pools_grid | a pool of bullets, lists in cells of a grid | 40.8 / 156.8 / 616.8 | 402 |
| timers_quests | a generic ring queue, timers, events, quests | 30.3 / 111.0 / 431.2 | 280 |

For `pools_grid` the cause is finding 3: without the texts of a frame it still keeps 599 of the 617 MB. For the other five the
growth was not split by cause. They use the changes that grow in the table below, inside functions.

## Which changes keep memory

`python3 findings/patterns.py ../target/release/fledge`: bytes a round that a release build keeps, for the change alone and
with one text of 40 bytes made in the same round.

| Change | in the loop | with a text | in a function | with a text |
|---|---|---|---|---|
| move_direct | 0 | 0 | 0 | 40 |
| move_let | 0 | 0 | 0 | 40 |
| move_let_changed | 0 | 0 | 0 | 40 |
| move_let_text | 0 | 0 | 11 | 56 |
| rebuild_nums | 0 | 0 | 0 | 0 |
| rebuild_enums | 0 | 0 | 0 | 0 |
| filter_items | 63 | 105 | 63 | 105 |
| state_literal | 0 | 0 | 0 | 0 |
| state_match | 16 | 61 | 16 | 61 |
| state_old | 0 | 47 | 0 | 47 |
| undo_enum | 0 | 0 | 11 | 56 |
| log_text | 0 | 0 | 0 | 0 |
| count_key | 0 | 0 | 0 | 0 |
| pool_nodes | 31 | 72 | 31 | 72 |
| ring | 0 | 0 | 11 | 56 |
| new_item | 0 | 0 | 0 | 0 |
| new_item_let | 0 | 0 | 0 | 0 |

- `state_match`, `state_old` and `pool_nodes` are findings 1 and 3: a value that a pattern or a `let` of the round names.
- `ring`, `undo_enum`, `move_*` in a function: the function stores a value that already exists, so the loop frees nothing.
  spec/memory.md says this in general ("a call to a function that keeps what it gets in other ways").
- `filter_items` is in spec/memory.md: items that are structs belong to the other array too.
