# Spec: a few more questions on the language

Hi Alex,
these came up while I was checking the pages of `spec/` with small programs. All modes agree except where I say so. I don't know which side you want to change, so I'm asking first. I'm happy to send a PR for any of them.

1. **Clauses that change something.** `contracts.md` says "Clauses may not change anything", but the compiler accepts it:

   ```
   fn first(xs: [int]) -> int ensures len(xs)>0&&pop(xs)>0 { return 1 }

   fn main() {
   	let a = [1, 2]
   	let _ = first(a)
   	print(len(a))      // run: 1, build --release: 2
   }
   ```

   Release builds don't check `ensures`, so the program does something else there. Is it a rule for the programmer, or should it be an error? A direct `push`, `pop` or `remove` in a clause would be easy to refuse. A function that changes its argument is harder.

2. **A string at the start of a `$"..."` value.** `strings.md` says that any expression may stand between `{` and `}`, and that it may have strings of its own. `$"{"-"+s}"` is refused with FDG0001, while `$"{("-"+s)}"` and `$"{upper("a")}"` work. Is this on purpose, because `{"` looks like JSON? Then the page could say so.

3. **An optional function with a result.** `errors.md` allows any type before `?` except `T?` and `T!`, but I found no way to write one for a function: `(fn(int) -> int)?` is FDG0002, and `fn(int) -> int?` is a function that gives an `int?`. A callback field that may be missing then needs a generic struct around it. Could a type stand in parentheses?

4. **A type parameter as a value of its interface.** `interfaces.md`: "a T becomes a `Shape` where one is expected". Inside `fn g[T: Shape](x: T)`, `let s: Shape = x` gives FDG0006 (`s` must be Shape, found T). Is that a limit to write down?

5. **A function of an interface named like a built-in.** SPEC.md says that a function with the name of a built-in replaces it. An interface with `fn len(s: Self) -> int` does the same: `len([1, 2])` in that file is FDG0016, and the message suggests `impl Sized for [int]`, which isn't possible for an array. Should the built-in stay for types that don't implement the interface?

6. **i128 and u128 from text or f64.** `int("5")`, `long("5")` and `f64("5")` work, `i128("5")` and `i128(5.0)` are FDG0006. `numbers.md` doesn't say it, and I found no other way to read an i128 from text.

7. **`target.os` outside of `if`.** An `if target.os=="ios" { nope() }` leaves the block out on other systems. In `target.os=="ios" ? nope() : 1` and `if target.os=="ios"&&nope()` the other side is still checked (FDG0005). `conditional.md` speaks only of `if`; a sentence that the rest is checked as always would help.

Tested on Linux x64 with 3a66fcb.

Thanks
