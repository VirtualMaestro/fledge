# `long(unchecked(a*b))` gives another number as soon as the program has a vector

branch: fix-checked-width
base: main

Hi Alex,
this is the fault from your HANDOFF, "`contains(xs, checked(a+b))` with ints counts in 64 bits as soon as the program uses a vector type". It is a bit larger than that: `unchecked` is hit too, and there the program does not only miss a stop, it gives a wrong number.

```
fn main() {
	let a = int(args()[0])
	print(vec3(1.0, 2.0, 3.0).x)
	print(long(unchecked(a*1000000)))
	print(contains([1, 705032704], unchecked(a*1000000)))
}
```

With 5000 this prints 5000000000 and `false`, in every mode. Without the line with `vec3` it prints 705032704 and `true`, which is what numbers.md says ("wrap at 32 bits first"). So a hash with `unchecked` changes when somebody adds a vector anywhere in the program. `let n: long = unchecked(a*b)` is the same, and with `checked` none of them stops.

**Cause.** The checker knows a whole `checked(x)` by the mark that its expression stood in parentheses (`Modes::bracket`). When a program has vectors, `src/shader/lower.rs` makes every operator new. It wanted to keep the mark, but read it from the new expression, where it is always false: `let paren = x.paren; *e = x; e.paren = paren`.

**Fix.** The mark is read from the old expression, before it is taken. That is the only line that changes in the compiler.

**Tests.** `tests/ok/checked_with_vectors.fdg` has the values, a case in `tests/modes.sh` has the stop, in all modes. Both fail without the fix. I also wrote a generator of int, long, u8 and i16 expressions with `checked` and `unchecked` and compared each program with itself plus one unused function that has a vector: 11 of the first 60 programs changed before, none of 460 now. The same with all files of tests/ok that have no vector: no difference.

I think it is small enough for 1.0.

Cheers
