# spec: three statements of generics.md that the compiler does not keep

Commit `3a66fcb`, Linux x64, the same with `run`, `--interpret` and `build --release`. For each one either the text or the compiler
could change, so these are questions.

## 1. `T!E` with a type parameter E

The text: "Type parameters work everywhere a type does: `[T]`, `{K: V}`, `T?`, `T!E`, `fn(T) -> U`, `Pair[T, int]`."

```
enum PE { A, B }

fn or[T, E](r: T!E, d: T) -> T = r??d

fn p() -> int!PE { fail(A) }

fn main() { print(or(p(), 5)) }
```

Expected: 5. Got: FDG0006 "the error after `!` is an enum, found E; `T!` alone holds a str". With `T!PE` in place of `T!E` it works.

When E comes from another argument, the message leads nowhere: `fn r[T, E](x: T, e: E) -> T!E { fail(e) }` gives "`fail` returns
an error, so this function must return a result: write `-> unknown!` in its header".

**Question:** should E be allowed as a parameter? If not, the text could say "`T!E` with an enum E of your own, not a parameter",
and the second message should not name `unknown`.

## 2. A type that comes from the result

The text: "Type arguments come from the arguments of a call, then from the type the result should have."

```
fn first[T](a: [T]) -> T? { return len(a)==0 ? none : a[0] }

fn main() {
	let r: int? = first([])
	print(r??8)
}
```

Expected: 8. Got: FDG0006 "an empty array needs a type: var items: [int] = []". What decides is the empty argument:

| Call | Result |
|---|---|
| `let r: int? = no()` with `fn no[T]() -> T?` | works |
| `let r: int? = first([])` | FDG0006 |
| `let r: [int] = dup([])` with `fn dup[T](a: [T]) -> [T]` | FDG0006 |
| `put(3, [])` with `fn put[T](x: T, a: [T]) -> int` | works |
| `put([], 3)` with `fn put[T](a: [T], x: T) -> int` | FDG0006 |
| `n({}, "a", 1)` with `fn n[K: key, V](m: {K: V}, k: K, v: V) -> int` | FDG0006 |
| `o(none, 3)` with `fn o[T](a: T?, d: T) -> T` | FDG0006 |

**Question:** should `[]`, `{}` and `none` wait for the other arguments and the result, as inline functions do ("checked last")?
If not, the text could say that they need a type that an earlier argument gives, or a written one. The message could name that way
too: `first[int]([])` instead of `var items: [int] = []`. When nothing tells the type at all, `let x = first([])`, the page
promises FDG0016 and the compiler gives FDG0006.

## 3. `abs` of u64 and u128 under `num`

The table: `num` allows `abs`, for int, long, u64, i128, u128, f32 and f64.

```
fn size[T: num](a: T) -> T = abs(a)

fn main() { print(size(u64(3))) }
```

Expected: 3. Got: FDG0006 "`abs` takes int, long, i128, f64 or f32, found u64 (in size[u64], where T is u64)". Plain `abs(u64(3))`
gives the same error. SPEC.md says that `abs(x)` takes "a number".

**Question:** should `abs` of an unsigned number give the number back, or should both tables name the types?

## What was checked and is as written

57 of 60 statements of spec/errors.md and spec/generics.md that were turned into small programs hold in all three modes, among them
all of spec/errors.md. The other three belong to points 1 and 2; point 3 came up beside them.
