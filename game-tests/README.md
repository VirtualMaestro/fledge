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
| [5](findings/5-generics.md) | `T!E`, types from the result, and `abs` of u64 in generics are not as written | the spec and the compiler differ |
| 7: [programs](findings/7-calls), [text](outbox/issue-calls.md) | a function that moves or stores an existing value makes the calling loop free nothing | "Limits" names other cases |
| 8: [programs](findings/8-callee-let), [text](outbox/pull-request-callee-let.md) | **use after free**: `let b = Box { item: p.cur }`, `p.last = b` in a function | no |
| 9: [programs](findings/9-mixed-store), [text](outbox/pull-request-mixed-store.md) | `Chase(w.units[i], path(m))` and `c ? a : b` of older values stop a loop from freeing | not written down |

## On a phone

`python3 android.py` runs `tests/semantics` with 1 and 8 threads and the game programs on an Android phone over `adb` and
compares the output. Not run on a phone yet: tried here only with a stand-in for `adb`.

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

For `pools_grid` the cause is finding 3: without the texts of a frame it still keeps 599 of the 617 MB. The first cause in all
six is finding 7: the main loop calls a function that stores a value which already exists, so it frees nothing, also not the
garbage of the frame. `python3 findings/live.py FLEDGE FILE.fdg 40000` shows which lines made what is still held:

| Program | What stays |
|---|---|
| ai_states | paths and the queues of their search, states, texts of `name` |
| crafting | 387 of 553 bytes are the names that `report` makes and joins; the rest is `waiting` and the orders |
| effects_revive | the arrays and effects that `step_effects` builds anew |
| inventory_undo | 289 of 331 bytes are the texts of `describe` |
| timers_quests | quests, their notes, events, `T?` items of the ring |

Way around: `report` and `describe` in functions that give only the length. Then crafting keeps 186 and inventory_undo 43
bytes a frame.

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

## Mutation testing

`mutate.py` changes one place of the compiler at a time and runs the 28 tests of keep loops, and `keep_named` of
`fix-let-store`, under ASan. cargo-mutants lists 30 005 mutants for `src/`, 886 of them in `src/own.rs`. One takes 20 to 40 s on
4 cores, so whole files are for the night and single functions for the day.

A first run, with the fix of finding 1 in place: 34 mutants of `aliases` and `Walk::old`, 14 caught, 20 missed.

- Two of the missed were real gaps: without the arms for struct, array and enum literals in `aliases` a program reads freed
  data. `tests/ok/keep_named.fdg` on `fix-let-store` now fails for both.
- The arm for map literals is never needed: a loop that stores a map literal with items in it is no keep loop.
- 14 make the compiler more careful than it has to be. From reading the code they only cost memory, which tests/memory.sh would
  have to see; that was not run for them.
- 3 are about `twice` (variables with two `let`s in `parallel`) in the code of the fix. Not explained yet.
