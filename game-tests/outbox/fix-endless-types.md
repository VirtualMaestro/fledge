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

Now, when there are more than 2,000 instances, the one made last is checked first, so depth 40 comes after 40 more steps: the program above gets its error in 0.1 s. After the first such error the other instances are not checked. Types whose names have more than 1,000,000 letters count as "ever larger" too. Long type names in these messages are cut at 200 letters.

The limit of 40 is as before. In the new order a program that ends can get there too, by a longer way through the same functions, so there it is an error only when the type names are longer than those of the first 2,000 instances. With fewer instances nothing changes. `check` of all `.fdg` files of the repository gives the same as main.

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

**Tests.** In `tests/fix.sh` and `tests/value_structs.sh`, and `tests/ok/generic_orders.fdg` for generics with many instances or long names that do end. The entry of FDG0022 in `spec/codes.md` has one more sentence.

Cheers
