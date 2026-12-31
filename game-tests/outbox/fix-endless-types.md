# `check` never ends for some generics, and panics on a few wrong programs

branch: fix-endless-types
base: main

Hi Alex,

three kinds of wrong programs that `check` should refuse with an error.

**1. Generics with ever larger types.** You have a limit for them (`DEEP`, "calls itself with ever larger types"), and it works when each instance makes one more. When it makes two, `check` runs without end:

```
fn f[T](x: T, n: int) -> int {
	if n == 0 { return 0 }
	return f([x], n-1)+f({1: x}, n-1)
}

fn main() { print(f(1, 3)) }
```

The instances are checked in the order in which they were made, so all 2^40 of them come before the first one that is deep enough. `struct N[T] { l: N[[T]]?, r: N[{int: T}]? }` does the same. And with `f(P { a: x, b: y }, P { a: y, b: x }, n-1)` the names of the types double with each step, and `check` takes all memory and dies after some 20 seconds.

What counts now is how often the types got longer, and not how many instances are inside each other. After 40 times it is an error, as before. From the 4th time on the instance made last is checked first, so the end comes after some 40 steps. After the first such error the other deep instances are not checked. When the types have more than 20,000 letters by then, that is "ever larger" too. Long type names in these messages are cut at 200 characters.

This also takes programs that main refuses though they end: a chain of more than 40 generic functions that call each other.

For the other programs nothing changes: I compared `check` of all `.fdg` files of the repository with main.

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

**3. A panic of `check`** on a generic function that is used as a value and has an unknown type in its signature. It is FDG0005 now, as without the last line:

```
fn same[T](x: T) -> Itm { return x }

fn main() { let f: fn(int) -> int = same }
```

**Tests.** In `tests/fix.sh` and `tests/value_structs.sh`, and `tests/ok/generic_orders.fdg` for the generics that end. The entry of FDG0022 in `spec/codes.md` has one more sentence.

Cheers
