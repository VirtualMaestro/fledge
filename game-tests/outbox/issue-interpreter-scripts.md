kind: issue

# A script that waits in its loop grows in the interpreter, and spec/embedding.md doesn't say so

Hi Alex,

I tried the way a game would run a script from spec/embedding.md: a coroutine with a loop that waits for the next frame.

```
struct Unit { x: float, state: str, path: [int] }

fn route(i: int) -> [int] = map(range(0, 8), k => i+k)

fn patrol() {
	let u = Unit { x: 0.0, state: "idle", path: [] }
	var i = 0
	while true {
		i += 1
		if len(u.path)==0||i%4==0 { u.path = route(i) }
		u.x += float(u.path[0]%3)
		u.state = i%2==0 ? $"walk {i}" : "idle"
		wait(1)
	}
}
```

Peak memory of the C host after 100,000 and after 400,000 resumes:

| | 100,000 frames | 400,000 frames |
|---|---|---|
| the interpreter (the default) | 17.7 MB | 30.0 MB |
| `fledge_context_jit(c, 1)` | 16.9 MB | 17.1 MB |

So about 41 bytes stay per frame for one unit with a path of 8 numbers. With 100 such units at 60 frames a second that is close to 0.9 GB an hour, and with longer paths more.

It is the same with `fledge run --interpret`: what a loop replaces in older data stays, except in a few simple loops. With `fn make(i: int) -> [int] = array(40, i)` and only `g.a = make(i)` in the loop, the peak is 22 MB after 50,000 rounds and 49 MB after 200,000. spec/memory.md says this for texts ("`run --interpret` frees replaced texts of any size in fields, but not in items and entries"), not for lists, maps and structs.

spec/streams.md says it in half a sentence ("With `--interpret`, a loop that keeps anything keeps every item"), and spec/concurrency.md for `parallel for`. "Coroutines" in spec/embedding.md doesn't say it at all, and there it matters most: short calls free everything at their end, but a coroutine lives as long as the level, and the interpreter is what a host gets when it doesn't ask for machine code. On systems that allow no code made at run time it is the only way.

Two questions:

1. Is it planned that the interpreter frees replaced values in such loops as compiled code does? The plan from own.rs is there, it only isn't used.
2. Until then, shall I send a PR that says it in spec/memory.md and spec/embedding.md, with the ways around it: `fledge_context_jit`, or the long-lived data on the side of the host and a short call per frame?

Cheers
