# f16 on the CPU: not rounded after an option, `??` or a generic function, unknown in maps and enums

Hi Alex,

spec/shaders.md says that the CPU rounds to the nearest f16 after each operation, as the GPU does. That holds for variables, fields, arrays, parameters, `for` and `map`, but not everywhere:

```
fn id[T](x: T) -> T = x

fn main() {
	let a = f16(0.1)
	let h: f16? = a
	print(a*a)                     // 0.0099945068359375, right
	print(id(a)*id(a))             // 0.009995117783546448, the f64
	if let x = h { print(x*x) }    // the same
	print((h??a)*a)                // the same
}
```

And `f16` is an unknown type (FDG0005) in a map `{int: f16}`, in an enum `Has(f16)` and in `fn(f16) -> f16`, although `f16?` and `[f16]` are fine.

The reason is the same for both: the lowering turns f16 into f64 before the types are known, and after that nobody can tell the two apart. My branch fix-vector-types lets the checker tell the lowering about such places for vectors, but it cannot do that for f16, as it sees an f64 there.

What would you like? I see three ways:

1. f16 becomes a type of its own in the checker, kept as an f64.
2. f16 is refused where it cannot be followed (options, generic functions), with a message that says so.
3. It stays, and spec/shaders.md names the places where it works.

It only matters for shader code that also runs on the CPU, so nothing for 1.0 as far as I see.

Thanks
