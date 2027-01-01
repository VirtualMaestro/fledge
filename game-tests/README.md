# Game programs as tests

Written from outside to find programs on which Fledge is wrong or keeps memory. Commit `3a66fcb`, Linux x64, clang 18.
The compiler and the runtime are not changed on this branch: each fix has a branch of its own, `fix-*` or `docs-*`.

## What was sent to the author

The table has what was sent up to 28 December 2026; all of that is in main. What came after is in `outbox/`, one file for each pull
request or issue.

| Pull request | In short |
|---|---|
| **Memory** | |
| [#6](https://github.com/chromealex/fledge/pull/6) [text](outbox/pull-request-let-store.md) | `let x = w.b`, `w.a = x` in a loop kept every text of the loop ([finding 1](findings/1-let-store.md)) |
| [#15](https://github.com/chromealex/fledge/pull/15) [text](outbox/pull-request-callee-let.md) | **use after free**: `let b = Box { item: p.cur }`, `p.last = b` in a function ([programs](findings/8-callee-let)) |
| [#16](https://github.com/chromealex/fledge/pull/16) [text](outbox/pull-request-mixed-store.md) | `Chase(w.units[i], path(m))` and `c ? a : b` of older values stopped a loop from freeing ([programs](findings/9-mixed-store)) |
| [#18](https://github.com/chromealex/fledge/pull/18) [text](outbox/pull-request-two-lets.md) | two values under names in a function that stores them ([programs](findings/10-two-lets)) |
| [#22](https://github.com/chromealex/fledge/pull/22) [text](outbox/pull-request-callee-loop.md) | a store from a loop of the function into a value that it gives away ([programs](findings/11-loop-in-callee)) |
| **Language and tools** | |
| [#8](https://github.com/chromealex/fledge/pull/8) [text](outbox/pull-request-interface-names.md) | a function name in two interfaces called the wrong one |
| [#19](https://github.com/chromealex/fledge/pull/19) [text](outbox/pull-request-js-numbers.md) | wasm32-browser: u64 above 2^63, small types, texts with a zero byte |
| [#23](https://github.com/chromealex/fledge/pull/23) [text](outbox/pull-request-rename.md) | `rename` and `query uses` missed places |
| [#24](https://github.com/chromealex/fledge/pull/24) [text](outbox/pull-request-generic-literal.md) | a wrong field in a generic literal crashed the compiler |
| [#31](https://github.com/chromealex/fledge/pull/31) [text](outbox/pull-request-stream-stop.md) | an error did not stop the stream of `sum`, `map` .. inside an expression: open files stayed |
| [#32](https://github.com/chromealex/fledge/pull/32) [text](outbox/pull-request-shader-constants.md) | shaders: wrong values of constants, internal errors |
| [#33](https://github.com/chromealex/fledge/pull/33) [text](outbox/pull-request-bind.md) | `fledge bind`: overloads, text results, types per processor |
| [#34](https://github.com/chromealex/fledge/pull/34) [text](outbox/pull-request-double-free.md) | a value with a second place in the round was freed twice: wrong output without an error |
| [#35](https://github.com/chromealex/fledge/pull/35) [text](outbox/pull-request-tests-callee.md) | tests only: 16 dangerous changes of the memory plan that no test saw |
| [#36](https://github.com/chromealex/fledge/pull/36) [text](outbox/pull-request-stream-in-loop.md) | the compiler panicked: `map` or `count` of a stream in a loop that stores new values |
| [#37](https://github.com/chromealex/fledge/pull/37) [text](outbox/pull-request-two-owners.md) | `w.at = w.two` at the end of a function: a node with two owners was freed, wrong data in release |
| [#38](https://github.com/chromealex/fledge/pull/38) [text](outbox/pull-request-place-first.md) | the compiler panicked on `f(node, c ? 1 : 2)`; `w.tree.k = turn(w)` wrote into freed memory |
| [#39](https://github.com/chromealex/fledge/pull/39) [text](outbox/pull-request-deleted-in-loop.md) | a release build missed FDG1035 in a loop over an array field of a deleted struct |
| [#40](https://github.com/chromealex/fledge/pull/40), on #36 [text](outbox/pull-request-item-setters.md) | a function that only sets an array item kept every value that it replaced |
| [#41](https://github.com/chromealex/fledge/pull/41) [text](outbox/pull-request-array-blocks.md) | an array that grew after it was made left 60 bytes a round in a loop that frees |
| [#42](https://github.com/chromealex/fledge/pull/42) [text](outbox/pull-request-stream-values.md) | `w.rows = map(stream, f)` in a loop kept every array and freed nothing |
| [#43](https://github.com/chromealex/fledge/pull/43) [text](outbox/pull-request-insert-older.md) | a loop with `insert` into an older array freed nothing |
| [#44](https://github.com/chromealex/fledge/pull/44) [text](outbox/pull-request-store-in-branch.md) | a list made and stored in a branch of `if` or `match`: the loop freed nothing |
| [#45](https://github.com/chromealex/fledge/pull/45) [text](outbox/pull-request-text-in-round.md) | a loop that only builds a text with `+=` and stores it freed nothing |
| [#46](https://github.com/chromealex/fledge/pull/46) [text](outbox/pull-request-var-never-set.md) | `var a = []` that is never set again was not planned like `let` |
| [#51](https://github.com/chromealex/fledge/pull/51) [text](outbox/pull-request-cut-alias.md) | a node cut out of a list while a variable stands on it: its next node was freed too early |
| [#54](https://github.com/chromealex/fledge/pull/54) [text](outbox/pull-request-step-frees.md) | the usual shape of a game, `for u in g.units { think(g, u) }` in `step`: 120 KB more with each frame |
| [#61](https://github.com/chromealex/fledge/pull/61) [text](outbox/pull-request-dead-items.md) | items that leave an array, targets in functions with loops |
| [#70](https://github.com/chromealex/fledge/pull/70) [text](outbox/pull-request-choice-of-literals.md) | a choice by `? :`, `??` or `match` between literals with older parts |
| [#71](https://github.com/chromealex/fledge/pull/71) [text](outbox/pull-request-free-parts.md) | a loop that cannot free its rounds frees what its other statements make |
| **Standard modules** | |
| [#69](https://github.com/chromealex/fledge/pull/69) [text](outbox/pull-request-std-small.md) | `zip.extract` into `""`, `reflect.decode` of wide structs, image sizes, keys of the terminal |
| [#9](https://github.com/chromealex/fledge/pull/9) [text](outbox/pull-request-json-small.md) | json: a small type out of its range ended the program |
| [#10](https://github.com/chromealex/fledge/pull/10) [text](outbox/pull-request-fs-copy.md) | fs: a copy onto itself emptied the file |
| [#11](https://github.com/chromealex/fledge/pull/11) [text](outbox/pull-request-log-lines.md) | log: a line break made a second line |
| [#20](https://github.com/chromealex/fledge/pull/20) [text](outbox/pull-request-postgres.md) | postgres: a lost transaction was reported as committed |
| [#21](https://github.com/chromealex/fledge/pull/21) [text](outbox/pull-request-sqlite-columns.md) | sqlite: columns of a statement after its table changed |
| [#25](https://github.com/chromealex/fledge/pull/25) [text](outbox/pull-request-mail.md) | mail: names in addresses, long lines, zero bytes |
| [#26](https://github.com/chromealex/fledge/pull/26) [text](outbox/pull-request-websocket-frames.md) | websocket: text that is not UTF-8, code 1009 |
| [#27](https://github.com/chromealex/fledge/pull/27) [text](outbox/pull-request-url-parts.md) | url: the host could change on the way through `build` |
| [#28](https://github.com/chromealex/fledge/pull/28) [text](outbox/pull-request-zip-extract.md) | zip: `extract` hid errors of writing |
| [#29](https://github.com/chromealex/fledge/pull/29) [text](outbox/pull-request-jobs-seconds.md) | jobs: a time too far away ran at once |
| **Documentation** | |
| [#7](https://github.com/chromealex/fledge/pull/7) [text](outbox/pull-request-docs-concurrency.md), [#12](https://github.com/chromealex/fledge/pull/12) [text](outbox/pull-request-docs-small.md) | lines of the spec that did not fit the compiler |

| Issue: the author has to decide | In short |
|---|---|
| [#2](https://github.com/chromealex/fledge/issues/2) [text](outbox/issue-http-proxy.md) | `https_proxy` makes `http.get` in a handler hold the thread ([finding 2](findings/2-http-libcurl.md)) |
| [#3](https://github.com/chromealex/fledge/issues/3) [text](outbox/issue-option-boxes.md) | a `T` stored into a `T?` keeps 16 bytes a store ([finding 3](findings/3-option-boxes.md)) |
| [#4](https://github.com/chromealex/fledge/issues/4) [text](outbox/issue-spec-gaps.md), [#13](https://github.com/chromealex/fledge/issues/13) [text](outbox/issue-spec-language.md) | what the spec does not say about the language and its built-ins |
| [#5](https://github.com/chromealex/fledge/issues/5) [text](outbox/issue-generics.md) | `T!E`, types from the result, `abs` of u64 in generics |
| [#14](https://github.com/chromealex/fledge/issues/14) [text](outbox/issue-spec-modules.md), [#30](https://github.com/chromealex/fledge/issues/30) [text](outbox/issue-spec-modules-two.md) | small things in the standard modules |
| [#17](https://github.com/chromealex/fledge/issues/17) [text](outbox/issue-calls.md) | a function that moves or stores an existing value makes the calling loop free nothing ([programs](findings/7-calls)) |
| [#72](https://github.com/chromealex/fledge/issues/72) [text](outbox/issue-what-still-grows.md) | what still grows ([programs](findings/8-rest)) |

Not tried: `spec/mobile.md` (needs a phone or a Mac), Metal and Direct3D for real, Windows and macOS as a whole.
Tried without a find: `cli`, `terminal`, `reflect`, `prop`, package versions, the language server, `lint --fix`.

## On a phone

`python3 android.py` runs `tests/semantics` with 1 and 8 threads and the game programs on an Android phone over `adb` and
compares the output. Not run on a phone yet: tried here only with a stand-in for `adb`.

## Programs

`python3 check.py ../target/release/fledge` checks them all in about 12 s: the same output from `--interpret`, `run` and
release, ASan and UBSan, and the peak at 100 000, 400 000 and 1 600 000 frames.

All six give the same output in every mode and are clean under ASan and UBSan. Five of them grow. Each prints `most` (or
`live and spare`), the largest number of live objects: it stays small, so the growth is not data of the program.

Peak memory of the release build in MB at 100 000 / 1 600 000 frames, 28 December (main is `919b15cd`):

| Program | What is in it | first run (`3a66fcb`) | main | main with #70 and #71 | bytes a frame now |
|---|---|---|---|---|---|
| ai_states | states in an enum with paths and targets in them | 17 / 225 | 17 / 230 | 5 / 48 | 29 |
| crafting | recipes of recipes, orders, a cache of plans | 55 / 854 | 56 / 873 | 20 / 287 | 182 |
| effects_revive | effects on units, death, revival | 45 / 683 | 2 / 2 | 2 / 2 | 0 |
| inventory_undo | bags in bags, an undo stack of commands | 33 / 509 | 34 / 520 | 6 / 69 | 43 |
| pools_grid | a pool of bullets, lists in cells of a grid | 41 / 617 | 42 / 632 | 42 / 628 | 400 |
| timers_quests | a generic ring queue, timers, events, quests | 30 / 431 | 21 / 304 | 21 / 304 | 194 |

What is left, each as a small program in `findings/8-rest`: boxes of `T?` that are made again when a node goes from list to list
(pools_grid), an object in two places for a moment (timers_quests, ai_states), and a cache that gives what it stores (crafting).
`python3 findings/live.py FLEDGE FILE.fdg 40000` shows which lines made what is still held. `tools/peak.c` measures.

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

## Time of single frames

`frames/spikes.fdg` measures each frame of a loop and prints the median and the worst one; run it three times, only a frame
that is slow at the same place each time counts. `frames/map_growth.fdg` shows the one it found: a map that grows moves all its
entries in one store.

## Random programs

`tools/` holds the generators. Each says in its first lines how to call it.

| Tool | What it compares |
|---|---|
| `shader_cpu_gpu.py` | random compute shaders: `run` and `--interpret` against SPIR-V on lavapipe; found `v.yx = v` and the shifts of 64-bit integers, `u+(k>>1)` |
| `int_u32_forms.py` | an int next to a u32 in a shader, one form at a time, CPU against lavapipe |
| `holders_fuzz.py` | keys, values and texts that are held while inner loops replace the map they came from (805 of 3,000 wrong before #194) |
| `last_store_fuzz.py` | a variable whose value moves with its last store: branches, `break`, `continue`, `return`, flags (`run` against `--interpret`) |
| `swap_out_fuzz.py` | items that `pop` and `remove` take out and one store, or a branch, takes over; the last item put in the place of another one; with FN=1 in functions with loops |
| `branch_stores_fuzz.py` | what `pop` takes out and one store in a tree of `if`s takes over: literals, options, maps, levels, functions |
| `records_fuzz.py`, `records_check.py` | many living units with maps and large arrays: at each free the table of records is compared with the whole list |
| `union_growth.py` | the peaks of a compiler with several memory changes against those with only some of them, for the programs of any generator (found a pair of PRs that grow only together) |
| `engine_idioms.py` | bytes a frame that 39 small engine subsystems (event queues, emitters, scene graph, tweens ..) grow by |
| `survivors_fuzz.py` | lists that a loop fills with the items of another one and that go back to its place, lists put into another one and emptied |
| `msan.sh` | the release C of programs under MemorySanitizer; an arena that is given back counts as unwritten again. All tests of Fledge are clean (the struct padding that `array(n, x)` looks at is left out: both answers are right) |
| `no_slices.py` | runs another generator with `pop` and `remove` where its programs shorten a list with a slice: a slice gives each item a second place, and then no wrong free can show |
| `keys_fuzz.py` | larger programs of the same kind |
| `takes_fuzz.py` | `pop` and `remove` on new values before and after their store, against `--interpret` or under ASan |
| `finds_fuzz.py` | functions that give back what they found, made, or both; loops store it next to stores that replace the same data |
| `queues_fuzz.py` | queues of events, options, structs and rows that loops fill and cut: slices, `filter`, `copy`, `pop`, second places |
| `patterns_fuzz.py` | `if let`, `match` and `??` on values that a call made, was given or found; stored in one place or more |
| `removers_fuzz.py` | functions that take items out of arrays and maps, and may name, store or give back the item before; `NEST=1`: levels and frames |
| `levels_fuzz.py`, `levels2_fuzz.py` | a loop over levels with a loop over frames: what a level holds is used after the frames; the second one has removals in the frames themselves |
| `take_fuzz.py`, `deep_fuzz.py` | takes of all kinds in frames; what may hold a value around a loop (match, closures, half made values, nested calls) |
| `borrow_fuzz.py` | arrays, maps and structs that functions read, fill or keep before a loop stores them: output of two compilers, in `run`, `--interpret` and release |
| `toml_fuzz.py`, `html_fuzz.py` | random TOML against Python's `tomllib`; `html.render` against what a browser would read |
| `regex_fuzz.py`, `regex_oracle/` | random patterns and texts: `std/regex` against the crate `regex` of Rust (12,000 cases, none differs) |
| `time_fuzz.py` | dates of the years 1 to 9999 in ten time zones, and each change of the clock there, against Python (45,000, none differs) |
| `url_csv_fuzz.py` | `csv` and `url.parse_query` against Python, `url.resolve` against node |
| `gives_fuzz.py` | functions that store an argument in some branch only; loops give them new values, older ones and variables |
| `given_loops_fuzz.py` | the same for functions with loops, early returns and two arguments |
| `adders_fuzz.py` | functions that make an item, store it and give it back |
| `swaps_fuzz.py` | swaps of two places, `a[k] = a[len(a)-1]` with `pop(a)`, and what only looks so |
| `moves_fuzz.py` | `swaps_fuzz.py` with values that `pop` or `remove` takes out and one or more stores take over |
| `short_fuzz.py` | loops of 2 to 5 statements over units, arrays, maps and buffers, most of them about one item and two arrays: read, change, store (STORY=.9) |
| `texts_fuzz.py` | the same for texts: a variable that inner loops change while the round holds its old text (STORY=.9) |
| `maps_fuzz.py` | maps and arrays that grow and are replaced, next to `delete` (`short_fuzz.py` and `texts_fuzz.py` do that with DEL=1) |
| `stmts.py` | memory: loops of one statement, or of random pairs of them, bytes that stay per round in each mode (needs `peak` next to it) |
| `mutant_programs.py` | the programs of `tests/ok` with small changes: the compiler must not panic, and all modes must agree |
| `mutant_shaders.py` | shader programs with small changes, all targets: no internal error, `spirv-val` and glslang take the result |
| `callee_fuzz.py` | functions that store what they make: the interpreter against release C under ASan |
| `callee_fuzz_mild.py` | the same with few shared values, so that more is really freed |
| `loop_fuzz.py` | loops that take values out with `pop` and `remove`, name them and store them; found the bug in the first version of #6 |
| `all_fuzz.py` | runs all generators that only print a program, one after the other, in every mode, some under ASan |
| `mixed_fuzz.py` | states with older and new parts, chosen by `? :`, `match` and `??`; found again the bug in the first version of #70 |
| `callee_fuzz.sh` | runs one seed of the three above |
| `shader_fuzz.py`, `vkrun.c` | compute shaders: the CPU against SPIR-V on lavapipe, and that HLSL, GLSL and MSL are written |
| `lint_fix.py` | a program before and after `fledge lint --fix` |
| `packages_model.py` | versions that `fledge` picks against a model written for the test |
| `lsp_fuzz.py` | random edits and requests to the language server |
| `bind_names.py`, `bind_impl.py`, `bind_layout.py` | bindings of random Windows names: they check, compile, and have the layout of mingw |
| `par_error_fuzz.py` | runtime errors in parallel code: the same error as without `parallel`, with 1, 2 and 8 threads |
| `reduce.py` | makes a failing program smaller |
| `stack_fuzz.py` | arrays that go between variables, loops, functions and older data: none may be seen after its place was given back |
| `order_fuzz.py`, `quiet_fuzz.py` | the order in which parts of an expression run, and stores whose right side changes the place |
| `stream_fuzz.py` | `any`, `all`, `sum`, `map` and others of a stream in the middle of other expressions; `arrays` as a fourth argument: of arrays too |
| `stream_rows.py` | writes programs with streams of arrays that a function keeps, in every place of an expression |
| `text_fuzz.py` | texts that are built, measured and changed, also where the last use may work in the text's own buffer |
| `name_fuzz.py` | a program with every kind of named thing, renamed to words that C, the runtime or the compiler use |
| `rename_fuzz.py` | `fledge rename` of any name to a new or a used one: the program must still do the same |
| `impact_fuzz.py` | a change of one place: every test that now fails must be named by `fledge impact` |
| `nesting_time.py` | time of check, run and build for a form that stands in itself 6 to 18 times deep |
| `modules_fuzz.py` | programs of several files with the same names in each, against one file with unique names |
| `lib_error_fuzz.py` | libraries whose calls fail at every place: memory and results after it |
| `try_fuzz.py` | failing calls with `?` in every place, also under ASan |
| `choice_fuzz.py` | random `c ? a : b` with `?` of errors in it, two compilers side by side |
| `commands_odd_files.py` | every command of `fledge` with empty, cut, binary and missing files |
| `long_text_fuzz.py` | texts of 1 byte to 200 KB that are kept, grown, replaced and shared |
| `large_growth.py` | built-ins on 300,000 items, so that they run on several threads: memory with 5 and with 20 rounds; `SAME=1`: the same output in all modes |
| `time_growth.py` | how the processor time of a loop over n things grows: 4 times the things may not take 7 times the time |
| `with_vector.py` | a program must not change when an unused function with a vector (or an operator and an interface) is added |
| `shuffled.py`, `shuffled_memory.py` | the functions and types of a program in another order: same results, same memory |
| `std_time.py` | how the time of functions of std/ grows on long and awkward input |
| `pkg_time.py` | the same for packages/ on plain and degenerate input (FLAT=1) |
| `server_time.py`, `ws_time.py` | http and websocket servers with very many small pieces |
| `compile_time.py` | time of `check`, `run` and `build --release` as a program grows, one kind of code at a time |
| `tall_time.py` | long expressions, one operator at a time: from which length the compiler crashes |
| `deep_forms.py` | nested code and calls up to the limit of the parser, all ways to run and build |
| `odd_limits.py` | programs at odd limits: types without end, hundreds of parameters, very long names and numbers |
| `width_fuzz.py` | int, long and small integer expressions with `checked` and `unchecked`, for `with_vector.py` |
| `with_features.py`, `with_features_memory.py` | adds a feature that the program does not use (interface, stream, global, vector, ...): results and memory must stay |
| `u32_fuzz.py` | numbers of every size in CPU code, with and without a vec2 |
| `scale_ops.py` | time of an operation on n and 4n items |
| `cmp.sh`, `okall.sh` | all modes of some programs side by side; the tests of tests/ok and packages in three modes |
| `bytes_fuzz.py`, `wide_fuzz.py` | numbers read from bytes; loops that become vector code |
| `export_short_fuzz.py` | exported functions with values at the edges, called from C |
| `vector_data.py` | json, reflect and config with vectors in data |
| `numbers_matrix.py`, `places_matrix.py` | every form of a value in every place that takes one |
| `same_choice.py`, `rounds_of_tests.py` | the tests of the repository with `x` written as `(c ? x : x)`, or run five times in a loop |
| `literal_growth.py` | which new values keep memory in which places |
| `kept.sh`, `hook.c` | which functions made the memory that a program still holds at its end |
| `live.sh`, `mtrack.c` | the large blocks that are still there at the end, by call stack |
| `shuffle_items.py` | the functions, structs and constants of a file in another order: the same output (`PEAK=1`: and the same memory) |
| `coverage_fuzz.py`, `debug_fuzz.py` | `test --coverage` names exactly the lines that never ran; gdb stops on every line of a `-g` build in the order in which they run and shows the right value |
| `tests_memory.py` | the body of each test in a loop: which ones keep memory from round to round |
| `all_parallel.py`, `parallel_map_fuzz.py` | every `map` that a release build may run on several threads does so, under ASan; random programs full of such maps |
| `reduce_rounds.py` | the smallest program whose peak memory still grows with the rounds |

`packages/*_model.py` check the packages (geometry, spatial, navigation, grid and others) against plain search with exact numbers;
`box3d/` has scenes for the physics engine and a program that repeats them in the C library. `embed/memory` watches a host in C. `embed/objects` gives random operations
to many objects, each in an exported memory of its own (`lib_memory_new`), with threads that change, calls in calls and errors.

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

A second run took the 67 mutants of the other functions of the memory plan in `src/own.rs` (`dyn_ok`, `kdrops`, `dcalls`,
`fresh_fn`, `born_top`, `only_used`) that the tests of the repository missed. Random programs found 3 of them, reading the code
with a program for each doubt 13 more.

- 16 are real gaps: 13 give wrong output, a crash or a read of wrong memory, and 3 make the compiler fail on a right program.
  The tests on the branch `tests-callee-uses` catch them all; for two of them only ASan sees it.
- 5 change nothing, 28 only cost memory.
- 18 make the compiler free more than before, and no program was found where that is wrong. That is not a proof.
- The same reading found a bug in the first version of #6: see `outbox/comment-let-store.md`.

Long runs of `loop_fuzz.py` then found a bug in main itself: a value with a second place in the round is freed twice
(`fix-double-free`, `outbox/pull-request-double-free.md`).

`tools/data_fuzz.py` writes programs with functions, closures, options, enums, maps, trees, streams, interfaces, generics, module variables and
nested loops over linked data; every
function works on a few places only, so that they meet more often. `tools/reduce_asan.py` makes a program that fails smaller. The
first long run found a bug in #16: `push(w.a, wrap(node(i)).opt??w.a[0])` kept a value of the round as an older one
(`outbox/comment-mixed-store.md`).

Standard modules against another implementation, no wrong answer found (the small differences are in `outbox/small-notes.md`):
`tools/json_fuzz.py` (random types and texts, also damaged ones, against Python), `tools/formats_fuzz.py` (csv, base64, hex, inflate,
zip and hashes against Python), `tools/regex_fuzz.py` with `tools/regex_ref` (against the regex crate of Rust) and
`tools/fixed_model.py` (exact arithmetic, needs mpmath), `tools/unicode_url.fdg` with `unicode_url.js` (Node with Unicode 17, all code points)
and `tools/time_model.fdg` with `time_model.py` (dates in eight time zones).
`collections_model.py`, `simd_fuzz.py`, `vector_model.py` and `audio_model.py` (numpy) found nothing either; `image_model.py` (Pillow) found
that `paste` and `resize` darken the edges of transparent pictures (branch `fix-image-alpha`).

`builtins_model.py` (the built-in functions of str, arrays and maps against Python): 16,200 runs, none wrong.
`cvalue_fuzz.py` (`@c value struct` and plain value structs against the same code in C, in every mode and as a library): 180 programs, layouts and
values right; it found that a vector in a struct was unknown after `if let`, in maps and in generic functions (`fix-vector-types`).
`vector_places_fuzz.py` (vector expressions, plain and with each part sent through options, maps, generic functions, closures): both forms must
print the same. `vector_copies_forms.py OLD NEW` tries each way to store a vector alone (branch `fix-interpreter-vectors`).
`delete_model.py` (`delete` of structs, arrays and maps in a changing graph, against a model that knows what is dead).
`map_values_fuzz.py` (maps of value structs, options, enums and u128 that go into older data in many ways: `--interpret` against release C under ASan).
`numbers_model.py` (all integer types, `checked`, `unchecked`, `--release` for UBSan) is right for 22,000 expressions. `floats_model.py`
(numpy) found that some powers of two do not print as the shortest text (branch `fix-shortest-text`). `fmt_fuzz.py` found nothing.

`tools/setter_fuzz.py` calls many functions that only store into their parameter; `tools/growth_fuzz.sh COMPILER SEED` prints how many
bytes a round such a program keeps while its live data stays as large, and `tools/reduce_growth.py` makes the program smaller.
`tools/contracts_fuzz.py FLEDGE SEED COUNT`: stores that break invariants through names, items, calls and loops, against a model: 10,000
tests, none wrong. `tools/modes.sh COMPILER FILE` runs one program in every mode.
`tools/wasm_fuzz.sh COMPILER FIRST LAST GEN` runs the programs of `data_fuzz.py` or `linked_fuzz.py` as wasm in node: 853 programs, none wrong.
They found `fix-item-setters` (`outbox/pull-request-item-setters.md`).

`tools/fresh_growth.py COMPILER SEED` writes loops of some 100 kinds of statements that store only new values, each into one
place, so memory must stay flat; any growth is a find. It leaves out the limits that spec/memory.md names. With all open
branches 702 programs were run: two grew, both by such a limit (an older value that moves to another place).
Measure peaks with `tools/peak.c`, not from a Python program: a child never shows less than its parent used.

`tools/pool_fuzz.py COMPILER FROM TO [asan]` writes search loops that store a new value and then end (`break`, `return`, a flag), in place
and in functions. It finds the error when a rule of `after` in own.rs is broken on purpose.

`tools/fixed_fuzz.py` compares `std/fixed` with exact fractions (40,000 cases, no difference), and `tools/collections_fuzz.py` all of
`collections` with a model in Python (900 programs in three modes, no difference).

`tools/alias_fuzz.py COMPILER FROM TO [--release]` writes programs that hold a node in a variable while it is cut out under another name.

## embed: Fledge as the script language of an engine

C hosts that link `libfledge.a` (`cc -O2 -I../include X.c ../target/release/libfledge.a -lm -lpthread -ldl`):

- `long.c`, `long.fdg`, `run.py LONG_PROGRAM [FACTOR] [CASES..]`: 21 kinds of work, up to millions of calls each, in the
  bytecode interpreter, the tree interpreter and machine code. The digests must be equal and the memory flat.
- `threads.c`: calls, coroutines, compile and free, and interrupts from seven threads at once; every answer is checked.
- `scene.c SCRIPT JIT`: runs `main` of a script. With `tests/semantics/simulation.fdg` (`parallel for` changed to `for`)
  it gives the same digests as the compiled program.
- `examples.sh FLEDGE SCENE [vg]`: every program of `tests/ok` as a script, against `fledge run`. 28 December: 161 give the
  same in all three modes, 45 are refused as the spec says (threads, module-level variables).

Found: `fledge_free` kept the machine code of a program (branch `fix-embed-code-memory`).

## Hot reload (`hot/`)

- `gen_rounds.py`: programs whose loops make things in each round and give them to small functions. An edit changes what
  such a function stores or gives back, which is what loops free memory by.
- `reload_fuzz.py HOST FIRST COUNT` (`host.c`, linked with `libfledge.a`): the host reloads a next version from inside the
  running loop. The answer must be that of one program which has all versions and picks by number. Bytecode and tree.
  `GEN=graph` takes the programs of `tools/callee_fuzz.py`; that generator sees no error even without the checks of `src/hot.rs`.
- `hot_run.py FLEDGE FIRST COUNT`: the same under `fledge run --hot`, machine code and `--interpret`.
  `TAKE=1`: also `pop` and `remove`, whose item a branch stores or gives up; `FAST=1`: machine code only. 1,000 programs with all our
  memory changes (1 Jan), no difference.

On #94 (29 Dec): 9,400 programs with 65,700 reloads taken in libfledge, 900 programs with 5,400 under `run --hot`: no
difference. With all checks of `src/hot.rs` off, 8 of 400 programs crash or differ, so the test sees such errors.

## Packages (`packages/`)

- `decimate_model.py`: random meshes for `packages/decimate` and the original meshoptimizer 1.3. 86,000 meshes: the same to the bit.
- `zstd_model.py`: `packages/zstd` against the C library. 13,300 files read, 7,100 written, 7,200 damaged ones: no wrong
  output, no stop. Fledge refuses some damaged Huffman streams that C takes, as its page says.
- `spatial_model.py`: `cells`, `moving`, `rtree`, `bvh`, `sweep` against a plain search with exact numbers, coordinates up to 2^62.
  Found two wrong answers of `cells` at the limit (branch `fix-spatial-segment`); with it 32,000 worlds are right.
- `atlas_model.py`: `packages/atlas` checked pixel by pixel. Found four cases where it refused what fits or took too much room
  (branch `fix-atlas`); with it 32,000 orders are right.
- `outline_model.py`: `geometry/outline` with exact numbers. Right but for the number of corners (`outbox/issue-outline-corners.md`).
- `bignum_model.py`: `packages/bignum` against exact numbers. Found a stop in `huge.approx` and a second rounding in `plus` and
  `minus` (branch `fix-huge`); with it 200,000 questions are right.
- `graphs_model.py`, `kd_model.py`: `packages/graphs` with proofs of the best answer, and `spatial/kd` against looking at every
  point. Right but for flows above 1,000,000,000 (branch `fix-max-flow`).
- `plane_model.py`: `geometry` and `geometry/plane` against exact fractions. `delaunay` had gaps and overlaps (branch
  `fix-delaunay`), the rest is right.
- `convex_model.py`: `geometry/convex` against the hull of all differences (needs numpy and scipy). No wrong answer, but contacts
  without points or `Unknown` (branch `fix-contact-points`).
- `mesh_model.py`: `geometry/mesh`: cuts, shards, parts and mass of 20,000 bodies are closed, on the right side and keep the volume
  (needs numpy). No error found.
- `grid_model.py`, `gametree_model.py`: `packages/grid` done the slow way, and `best_move` against every line of play. No error
  found; only the comment of `watershed` promises more than it does.
- `nav_model.py`: `path`, `distances`, `next`, `jump_path`, `free_path`, `sight`, `pull`, `regions` and `repair` of `packages/navigation`
  against Dijkstra and exact lines. `sight` missed free lines, and not the same ones from both ends (branch `fix-grid-sight`).
- `agents_model.py`: plans of `navigation/agents` against a search over the places of all agents at once. `best` could give a dearer
  plan than the best one with links of two ticks or more (same branch).
- `volume_model.py`: `navigation/volume`, `volume_field` and `volume_regions` against a plain search. 9,300 spaces, no wrong answer;
  `volume_regions.path` kept all its garbage (branch `fix-crowd-spread`).
- `crowd_model.py`, `sphere_model.py` (needs numpy): `spread` slowed agents down that are pushed from behind; `cell_at` and `walk`
  were wrong on fine spheres (same branch).
- `navmesh_model.py`: `navigation/mesh` and `corridor`: a way exactly when the floors are joined, on the floor all along, and an agent
  that arrives. 281 of 16,000 meshes were wrong (same branch); with it 48,000 are right.
- `ground_model.py`: `navigation/ground` on slabs and boxes: an updated ground is the same as a new one, floors have support, room
  and distance to walls. 76,000 grounds, no error found.
- `linear_model.py`: all of `packages/linear` against exact fractions. `solve` and `least_squares` gave wrong answers after a value
  that had stopped at 2^31, and `normalize` stopped for four parts of -2^-32 (branch `fix-solve-limit`); with it 200,000 are right.
- `glyphs_model.py`: `packages/glyphs` against FreeType and HarfBuzz on all fonts of the machine (needs fonttools, freetype-py,
  uharfbuzz, numpy). Scaled parts were scaled twice and a third of the fonts had no kerning (branch `fix-glyphs`). With `DAMAGE=1`
  it damages the files: 2,500 of them, no stop.
- `unwrap_model.py`: `packages/unwrap` on random meshes: places, overlaps, gaps, sides. In 24 of 3,600 cases triangles of one
  chart lay on each other (branch `fix-unwrap`). Needs numpy.
- `planning_model.py`: `packages/planning` against a plain search: 11,000 cases, no error.

`packages/sampling_check.fdg` and `packages/noise_check.fdg` run beside the files of their package: `disk` nearly empty in thin boxes and
`latin` beside its parts (branch `fix-sampling`); the slopes of all kinds of noise are right.

`packages/growth.py` puts about 60 calls of the packages into loops of their own and lists those whose memory grows with the
rounds. On main b7e8913a: gametree (15 KB a move and more), sweep, bvh.rebuild, cells, rtree, unwrap, regions.

`strides.py` compares `build` and `build --release` on random loops over arrays (loops without index checks, main b7e8913a).
- `tests_release.py FLEDGE FILE...`: the tests of files as release builds through C; `fledge test` has no such mode. All
  files of `packages/`: 86 files with 258 tests, half a minute, all right.
