# Long expressions crash the compiler, and `build -g` doubles its time with every nested `if let`

branch: fix-tall-expressions
base: main

Hi Alex,
three problems with long or deeply nested code. Nobody writes such code by hand, but generators do, and so do agents (tables turned into one expression, long conditions).

**1. A stack overflow of the compiler.** The parser refuses an expression higher than 3000 (`tall`, "this expression is too long; split it with a variable"). But the stack ends earlier: `x+x+...` crashes `check`, `run` and `build` from about 1,900 operators, `??` from about 1,600, `a.b.c...` and indexes from about 2,400. A template string is turned into a sum after the parser, so nothing limits it, and `run` crashes with some 8,000 values in one text.

Most of the stack goes to `infer_inner` of the checker, more than 3 KB per level. Operators now go straight to `bin`, without it, and 3000 of them fit again. For all other expressions the limit is 1000. A chain of `??` is parsed in a loop, before that 60,000 of them crashed the parser itself. A template counts as a sum of its pieces.

**2. `build --release` and `build -g` fail on code that `run` takes.** With clang, from about 128 levels, or about 100 `??` in a row, the answer is FDG0000, "bracket nesting level exceeded maximum of 256". The parser allows 200 levels, and one level can be several blocks of C. clang gets `-fbracket-depth=8192` now, also for mobile and wasm. gcc has no such limit.

**3. `build -g` takes twice as long with every nested `if let`.** `local_names` in debuginfo.rs walks the body of a `match` twice, so 20 levels are fine, 26 take a hundred times longer, and 40 never end. Now it walks them once.

**Tests.** A new script, `tests/tall.sh`, in the part `language`. It runs long and nested code near the limits with `run`, `--interpret`, `--release` and `-g`, and checks that longer code gets FDG0002. All files of `tests/ok` give the same as before.

One thing I left as it is: in a chain of about 2,000 functions that each pass their data to the next one, `run` and `build --release` overflow the stack in own.rs (`plan_in` and `kdrops_of` call each other). I do not think any real program has that.

It can wait for 1.1, as you like.

Cheers
