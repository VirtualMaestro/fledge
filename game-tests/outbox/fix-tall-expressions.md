# Long expressions crash the compiler, and `build -g` doubles its time with every nested `if let`

branch: fix-tall-expressions
base: main

Hi Alex,

three problems with long or deeply nested code. Nobody writes such code by hand, but generators do, and so do agents (tables turned into one expression, long conditions).

**1. A stack overflow of the compiler.** The parser refuses an expression higher than 3000 (`tall`, "this expression is too long; split it with a variable"). But the stack ends earlier: `x+x+...` crashes `check`, `run` and `build` from about 1,900 operators, `??` from about 1,600, `a.b.c...` and indexes from about 2,400. A template string is turned into a sum after the parser, so nothing limits it, and `run` crashes with some 8,000 values in one text.

Most of the stack goes to `infer_inner` of the checker, more than 3 KB per level, and to `expr` in cgen.rs, 2 KB. Operators, also those of vectors and matrices, now go around both, and a sum of 2,000 numbers fits with some room (3 to 6 MB of 8). The limit of the parser is now 2,000 operators, or 1,000 of anything else (`??`, fields, slices, calls), and what is inside `c ? a : b`, `match` and `{k: v}` counts too.

This refuses a few programs that ran before: chains of 1,000 to about 1,400 `??`, to 1,600 slices `[0..]`, and to 2,300 fields. Sums of vectors and matrices ran up to about 2,200 operators, and long expressions inside each other (700 `??` around a `c ? a : b` with 700 `??` in it) ran too. Sums of numbers and texts lose nothing, they crashed before 2,000.

A template string is added up in groups of 500 pieces, so a long text with values is not a tall expression: `run` takes any number of values in one text. (`build --release` takes minutes for thousands of values in one text or for a sum of 2,000 matrices. That is the C compiler, and the C is the same as before.) A chain of `??` is parsed in a loop, before that 60,000 of them crashed the parser itself.

With `run --hot` the changed file is compiled in a thread with 2 MB of stack, so there it crashed from about 600 operators. That thread has 8 MB now.

**2. `build --release` and `build -g` fail on code that `run` takes.** With clang, from 128 levels, or 128 `??` in a row, the answer is FDG0000, "bracket nesting level exceeded maximum of 256". The parser allows 200 levels, and one level can be several blocks of C. clang gets `-fbracket-depth=8192` now, also for mobile and wasm. gcc has no such limit.

**3. `build -g` takes twice as long with every nested `if let`.** `local_names` in debuginfo.rs walks the body of a `match` twice, so 20 levels are fine, 26 take about fifty times longer, and 40 never end. Now it walks them once.

**Tests.** A new script, `tests/tall.sh`, in the part `language`. It takes about 20 seconds. It runs long and nested code near the limits with `run`, `--interpret`, `--release` and `-g`, and checks that longer code gets FDG0002. All files of `tests/ok` give the same as before.

Cheers
