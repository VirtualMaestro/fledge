# interfaces: a function name in two interfaces calls the one that is meant

Hi Alex,
`spec/interfaces.md` says that two interfaces may have a function of the same name. If one type implements both, the call always goes to the interface that is written first, without an error:

```
interface A { fn tag(s: Self) -> str }
interface B { fn tag(s: Self) -> str }
struct P { x: int }
impl A for P { fn tag(p: P) -> str = "a" }
impl B for P { fn tag(p: P) -> str = "b" }
fn show[T: B](x: T) -> str = tag(x)

fn main() {
	let b: B = P { x: 1 }
	print(tag(b))                // a, expected b
	print(show(P { x: 1 }))      // a, expected b
}
```

It is the same in all three modes, and a default body that calls another function of its interface is affected too. If the two functions have different results, the program doesn't compile, with an error at the interface.

There were two causes. The function that dispatches on a value of `B` called plain `tag`, and an instance of a generic no longer knows which constraint its type came from. Now the dispatching function names its interface (`B::tag`), and the check of the generic itself remembers for each call which interface the type parameter gave, so the instances use the same one. The number of arguments also tells them apart.

What is left is a call on the type itself, `tag(P { x: 1 })`, or on a `[T: A + B]`. Nothing says which one is meant there, so I made it FDG0016 with a hint, instead of silently taking the first. This is the one change that can stop a program that compiled before. If you'd rather have something like `B.tag(p)` for this, tell me and I'll change it.

One place where you may want it different: inside `impl B for P`, a call `tag(p)` is refused too. It could also mean B there, as in a default body.

Tests: a new one in `tests/ok/interfaces.fdg` (it fails on the old compiler) and three error cases in `tests/interfaces.sh`. The page and FDG0016 in `spec/codes.md` have a line each.

I ran all of `tests/ok` and more than 20 of the shell tests (interfaces, errors, spec, semantics, modules, emit_c, agents, lsp and others) on Linux x64, all passed. I did not run the graphics part, macOS or Windows.

Cheers
