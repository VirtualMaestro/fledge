# tests: the core of a whole game goes through the same states on every system
branch: test-simulation

Hi Alex,
tests/semantics compares the single rules of numbers and values on every system. This adds a program that uses them together, as an engine will: 300 units on a grid with states, paths and targets, bullets, a market in `fixed.Q32`, a log, `random.pcg`, f32 and f64, maps, `sort_by`, a `parallel for`. After every 40 of the 400 ticks it prints a digest of the whole world.

Replays and lockstep games need exactly this: one wrong last bit somewhere, and after some seconds two machines have different fights.

At tick 200 the world is saved with `reflect.encode`, decoded and goes on, and the digest is that of the encoded bytes. So the test also says when the binary form of a save changes or differs between systems.

Here all modes give the same with 1, 2 and 8 threads (`run`, the bytecode VM, the tree interpreter, `build`, `build --release`). It takes 0.02 to 0.4 s a run. To see that it is sensitive I compiled its C with `-ffp-contract=fast` and with `-ffast-math`: both differ from the first line on. I could only run Linux x86-64, your CI has to show the others. If one of them differs, that is a find and not a mistake of the test: `sin`, `pow` and the like are left out.

spec/numbers.md said that only macOS arm64 is compared so far. CI does it on all of them since a while, so I changed that sentence. Nothing in the compiler changes.

Cheers
