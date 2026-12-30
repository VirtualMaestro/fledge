# `v.yx = v` gives (1, 1) for (1, 2) in `build --release` and with `--interpret`

branch: fix-swizzle-self
base: main

Hi Alex,
a vector that goes into its own lanes comes out different in the backends:

```
fn main() {
	var a = vec2(1.0, 2.0)
	a.yx = a
	print($"{a.x} {a.y}")
}
```

`run` and `build` print `2.0 1.0`, as the GPU does. `build --release` and `run --interpret` print `1.0 1.0`. No error, only a wrong number.

The C was

```
v0.f1 = v0.f0;
v0.f0 = v0.f1;
```

so the second lane was read after the first one was written. The same for fields and items (`body.pos.yzx = body.pos`, `xs[1].zxy = xs[1]` with `--interpret`), and for `ivec`s.

Now the C backend takes the value into a variable first when the right side is a variable, a field or an item and more than one lane is written. The function of the prelude, which the interpreter calls, reads all lanes before it writes the first one. `a.yx = a.xy` and `a.yx += a` were right before and stay as they are.

The new test `tests/ok/swizzle_self.fdg` gives the same in all modes. I found it with random shader programs that I run in each mode and on lavapipe.

Cheers
