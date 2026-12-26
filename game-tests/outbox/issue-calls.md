# A function that moves or stores an existing value makes the calling loop free nothing

Hi Alex,

I tracked down why my six small game programs all grow (145 to 560 bytes a frame, while their live data stays the same size). The main reason is the same in all six, and it's a very ordinary piece of code:

```
struct Unit { id: int, name: str }
struct World { alive: [Unit], dead: [Unit] }

fn bury(w: World) { push(w.dead, remove(w.alive, 0)) }

fn revive(w: World) { push(w.alive, remove(w.dead, 0)) }

fn main() {
	let w = World { alive: map(range(0, 4), i => Unit { id: i, name: "unit" }), dead: [] }
	var n: long = 0
	for i in 0..int(args()[0]) {
		bury(w)
		revive(w)
		n += len("round "+str(i)+" of a game that goes on for a long time")
	}
	print(n+w.alive[0].id)
}
```

Nothing here makes data that lives on, but the text of every round stays. With the two lines of `bury` and `revive` written in the loop itself it is flat. The same happens with the usual `add`:

```
fn add(w: World, u: Unit) {
	push(w.last, u)
	if len(w.last)>8 { remove(w.last, 0) }
}
```

called as `add(w, Unit { id: i, name: "unit" })`. If `add` gets `i` and makes the unit itself, it is flat.

Peak of a release build in MB (3a66fcb, Linux x64):

| Rounds | 100,000 | 400,000 | 1,600,000 | 6,400,000 |
|---|---|---|---|---|
| `bury` and `revive` | 8.8 | 24.8 | 88.8 | 344.8 |
| the same lines in the loop | 1.9 | 1.8 | 1.8 | 1.8 |
| `add(w, Unit { .. })` | 8.8 | 30.9 | 112.8 | 442.8 |
| `add(w, i)` that makes the unit | 1.9 | 1.9 | 1.9 | 1.9 |

**Why.** `own::dyn_ok` lets a function store into its parameters' data only a literal or a value that a call made. Anything that already exists (a parameter, `w.a[i]`, what `remove` gives, a value from a pattern such as `Walk(p, i) => a.state = Walk(p, i+1)`) takes the function out of `Facts::pkeep`. The loop that calls it then "keeps in an unknown way", so it is not a keep loop, and neither is any loop around it.

**What a rule could look like.** I tried it in a rough prototype: `dyn_ok` also accepts a value that the function reaches from its parameters (fields, items, a `let` that never changes, a pattern, the item of a `for`, what `pop` and `remove` give). It needs a few conditions to stay safe:

1. At the call, every argument that such a value may come from has to be older than the loop whose arena the call gets, as in `Walk::old`. Otherwise that loop is no keep loop.
2. If the caller itself takes the arena of its caller, the argument has to come from its own parameters.
3. The types that the function stores this way (`aliases`) go into `shared` of the calling loop before `dcalls`, also through several calls. Otherwise another function frees a value that now has two places.
4. `kdrops` must not free what `pop` or `remove` gives when it is stored again. The comment there relies on `dyn_ok` refusing that today. The prototype still refuses the direct `push(b, pop(a))`, so `bury` above still grows with it, and `let x = remove(..)`, `push(.., x)` doesn't.
5. Hot reload has to refuse a change of these facts, like it does for the other ones.

The backends need no change. With the prototype `effects_revive`, one of the games, goes from 447 to 63 bytes a frame. The other five don't change, because each has one more blocker. The common ones are an argument that is made in the round (`add(w, Unit { .. })`, `record(p, Take(it))`), which would have to be moved to the arena before the call, and a literal in a function with an older part and a new part.

I don't think that should be a pull request from me, since it changes the first rule of the memory model. But I can clean the prototype up if you like the direction.

**Question.** Is this planned together with the map cache for 1.1? If it stays for 1.0, "Limits" in spec/memory.md could name it. Right now the list there has "a struct or array from a variable that it declares inside an `if` or a loop", which reads as if moving an item in a function were fine. A sentence such as this would have helped me:

> one that calls a function which stores a value that already exists (a parameter, `w.a[i]`, what `remove` gives) into data older than the loop

A way around that works today: put what only the frame needs into a function that gives a number. In one of my games `len(report(s))` became `report_len(s)`, and the growth went from 558 to 186 bytes a frame.

Thanks!
