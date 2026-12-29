# `let _ = f()` may stand twice in a block

branch: fix-ignored-twice

Hi Alex,

a call that can fail can't stand alone, so `let _ = f()` is the short way to drop its error. It works once per block:

```
let _ = fs.remove("a.tmp")
let _ = fs.remove("b.tmp")   // FDG0004: `_` is already defined in this block; pick another name
```

The same comes for `fn f(_: int, _: int)` and `(_, _) => 5`.

Now `_` may be declared any number of times. It is one condition in `declare`, nothing changes behind the checker, since variables are known by number from there on. `spec/errors.md` gets a row for `let _ = save()`, it only had `if let _`.

The test `tests/ok/ignored_names.fdg` gives the same in `run`, `--interpret`, `--hot`, `build`, `build -g` and `build --release`, also under ASan.

Cheers
