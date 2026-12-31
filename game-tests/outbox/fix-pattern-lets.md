# Loops that free: a value that `if let` or `match` takes out of a new one can move

branch: fix-pattern-lets
base: main

Hi Alex,
`let x = item(i)`, `g.best = x` is fine in a keep loop: the call made x, nothing uses it after the store, so it moves. The same value out of a function that can fail was not:

```
if let x = load(s) { g.best = x }

match event(i) {
	Got(x) => { g.last = x }
	Say(x, names) => {
		g.last = x
		g.log = names
	}
	_ => {}
}
```

These loops kept nothing for the round, so all that a round made stayed.

When the value that the pattern is on is new (`new_value`: a call that gives back only what it made), its parts are new too, and no two of them are the same data. So a variable of the pattern is as good as one of a `let`. In src/own.rs `alone` now accepts it, and `after` knows that an arm declares it. All other conditions stay: nothing uses the variable after the store, it has no other name, only new values went into it.

Peak memory of tests/memory/pattern_lets.fdg, 1,000,000 rounds:

| | before | after |
|---|---|---|
| `build --release` | 208 MB | 2 MB |
| `fledge run` | 257 MB | 17 MB |

I tested it with random programs whose functions give new values, older ones or both, and whose loops change the value, name it again and store it once or more: 11,000 with `fledge run` and 1,000 release builds under ASan, all the same as `--interpret`. New tests: tests/ok/pattern_lets.fdg and tests/memory/pattern_lets.fdg. One line in spec/memory.md.

It is not urgent, so it can wait for 1.1.

Cheers
