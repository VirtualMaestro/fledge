# A callback that a program never gives keeps nothing

branch: fix-unmade-callback
base: main

Hi Alex,

`packages/planning` keeps the memory of every search, also when the program only asks for a plan and drops it:

```
use planning

fn main() {
	let a = [planning.Action { cost: 8, needs: planning.always(), set: 2, clear: 0 }, planning.Action { cost: 2, needs: planning.always(), set: 1, clear: 0 }, planning.Action { cost: 3, needs: planning.Condition { yes: 1, no: 0 }, set: 2, clear: 0 }]
	var s = 0.0
	for i in 0..400000 {
		if let p = planning.plan(0, planning.Condition { yes: 2, no: 0 }, a, 1000, 10000) { s += f64(p.cost) }
	}
	print(s)
}
```

There are two reasons, and each is enough to keep it:

- `_plan` can tell what it does through `tell: fn(Note)?`. This program gives no such function, so no value of the type `fn(Note)` is ever made. The analysis took a type without values as one that keeps things. Such a call can never run, so it counts as keeping nothing now. Types that C functions or exported functions can give are left out, as before.
- `test "told"` in the package has a callback that pushes the notes into an array. `run` and `build` never run it, but it still made the type a keeping one for every program that uses the package. Now the bodies of tests are left out before the analysis, unless the command is `test`. It is the same in the interpreter.

Peak memory:

| program | main | here |
|---|---|---|
| `planning.plan`, 400,000 times (above) | 317 MB | 2 MB |
| tests/memory/no_callback.fdg | 501 MB | 2 MB |

`planning.split_task` and `planning.tick` stop growing in the same way.

To check that the first rule is safe I built a compiler that traps in each call of such a type and ran the tests of `tests/ok`, `packages` and `std` with it: none was reached.

The rule depends on seeing every function value that the program makes. (fix-stream-in-expression) closes a hole there, `any(q, x => add(h, a => ..))` of a stream in a condition, so its commit is in here too.

With `--hot` and in libraries nothing changes, because later code may give a callback there.

In claude/last-1229 the line `let mut quiet` in src/fast.rs changed too, so there is a small conflict: your two statements stay, and my block goes behind them, before the `loop`.

Cheers
