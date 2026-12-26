# generics: three things in spec/generics.md that don't work as described

Hi Alex,
I checked `spec/errors.md` and `spec/generics.md` against the compiler. Almost everything matches, but these three don't. In each case either the text or the compiler could change, so I'd like to know what you intended.

**1. `T!E` with a type parameter E**

The page says that type parameters work everywhere a type does and lists `T!E`.

```
enum PE { A, B }

fn or[T, E](r: T!E, d: T) -> T = r??d

fn p() -> int!PE { fail(A) }

fn main() { print(or(p(), 5)) }
```

I expected 5, but got FDG0006: "the error after `!` is an enum, found E; `T!` alone holds a str". With `T!PE` it works.

Also, `fn r[T, E](x: T, e: E) -> T!E { fail(e) }`, called with an enum value, suggests writing `-> unknown!` in the header, which doesn't help.

Should E be allowed as a parameter here?

**2. Types that come from the result**

The page says: "Type arguments come from the arguments of a call, then from the type the result should have."

```
fn first[T](a: [T]) -> T? { return len(a)==0 ? none : a[0] }

fn main() {
	let r: int? = first([])
	print(r??8)
}
```

I expected 8, but got FDG0006: "an empty array needs a type". It works when there are no arguments (`fn no[T]() -> T?`), so the empty array seems to be the problem. The order matters too: with `fn put[T](x: T, a: [T]) -> int`, `put(3, [])` is fine, but with the parameters swapped `put([], 3)` fails. The same goes for `{}` and `none` as the first argument.

Should they wait for the other arguments and the result, like inline functions do? If not, the message could suggest `first[int]([])`.

**3. `abs` of u64 and u128**

The table says that `num` allows `abs` and includes u64 and u128.

```
fn size[T: num](a: T) -> T = abs(a)

fn main() { print(size(u64(3))) }
```

This gives FDG0006: "`abs` takes int, long, i128, f64 or f32, found u64". Plain `abs(u64(3))` does the same. Should it just return the number, or should the table exclude them?

Tested on 3a66fcb, Linux x64, same result in all modes.

Cheers
