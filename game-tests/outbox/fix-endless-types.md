# `check` never ends for some generics, and `run` panics on a value struct that holds itself

branch: fix-endless-types
base: main

Hi Alex,
two things that `check` should refuse and does not.

**1. Generics with ever larger types.** You have a limit for them (`DEEP`, "calls itself with ever larger types"), and it works when each instance makes one more. When it makes two, `check` runs without end:

```
fn f[T](x: T, n: int) -> int {
	if n == 0 { return 0 }
	return f([x], n-1)+f({1: x}, n-1)
}

fn main() { print(f(1, 3)) }
```

The instances are checked in the order in which they were made, so all 2^40 of them come before the first one that is deep enough. `struct N[T] { l: N[[T]]?, r: N[{int: T}]? }` does the same. And with `f(P { a: x, b: y }, P { a: y, b: x }, n-1)` the names of the types double with each step, and `check` takes all memory and dies after some 20 seconds.

Now, from depth 4 on, the instance made last is checked first, so depth 40 comes after 40 steps. After the first such error the other deep instances are not checked. A type name longer than 2,000 characters counts as "ever larger" too. Long type names in these messages are cut at 200 characters.

For normal programs nothing changes: I compared `check` of all files in `packages` with main, and the C of the generic files in `tests/ok`, and both are the same.

**2. A value struct that holds itself.** `check` takes it, and the program runs as long as the struct is not used. Then `run` and `build` panic ("entered unreachable code"), and `--interpret` overflows the stack:

```
value struct V { a: int, b: V }

fn f(v: V) -> int = v.a

fn main() {
	let l: [V] = []
	if len(l) > 0 { print(f(l[0])) }
}
```

It is FDG0022 now, also when it goes through another value struct or a generic one.

**Tests.** In `tests/fix.sh` and `tests/value_structs.sh`. The entry of FDG0022 in `spec/codes.md` has one more sentence.

It can wait for 1.1, as you like.

Cheers
