# reverse of value structs of more than 256 bytes writes over the stack

branch: fix-reverse-large
base: main

Hi Alex,

```
value struct Bone {
	a: mat4
	b: mat4
	c: mat4
	d: mat4
	n: int
}

fn bone(n: int) -> Bone = Bone { a: mat4(1.0), b: mat4(2.0), c: mat4(3.0), d: mat4(4.0), n: n }

fn main() {
	let a = [bone(1), bone(2), bone(3)]
	reverse(a)
	print(a[0].n, a[1].n, a[2].n)
}
```

`run` and `build` stop with `*** buffer overflow detected ***`, and so does `fledge` itself, because the runtime is in it. The interpreter prints 3 2 1. A compiler without that check in libc just writes over the stack.

`tn_reverse` swaps two items through a buffer of 256 bytes, but a struct that is declared as `value struct` has no limit. Now it swaps larger items in pieces.

`tests/ok/large_values.fdg` uses such a struct in sort_by, slice, insert, push, pop, remove, filter, array, maps, options, channels, spawn and parallel for. Only reverse was wrong.

Cheers
