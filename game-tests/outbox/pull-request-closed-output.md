# `fledge spec | head` ends with a Rust panic

branch: fix-closed-output
base: main

Hi Alex,

`fledge spec | head -20` prints the 20 lines, and then

```
thread 'main' panicked at /rustc/.../library/std/src/io/stdio.rs:1168:9:
failed printing to stdout: Broken pipe (os error 32)
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

Every command that prints does this when the reader leaves early: `check`, `api`, `context`, `query`. Agents cut long output with `head` all the time, and this text looks to them like a crash of the compiler.

Now the command ends without a word, with 141, the code that a shell gives other programs in this case and that a built Fledge program has too. When the output cannot be written for another reason, such as a full disk, it says "the output could not be written: No space left on device" and gives 1, as `fledge run` does for a program.

It is a panic hook at the start of `main`, so no `println!` had to change.

Test: a new part of `tests/write_errors.sh`.

Cheers
