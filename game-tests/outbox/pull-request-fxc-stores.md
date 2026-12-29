# Direct3D 11: FXC loses fields that a shader writes to a buffer

branch: fix-fxc-stores

Hi Alex,

another bug of FXC, but a bad one, as the shader is so usual:

```
struct P {
	id: int
	hp: float
	pos: vec2
	speed: float
	kind: u32
}

@compute(1)
fn go(@builtin(global_invocation_id) id: uvec3, a: [P], o: [P]) {
	let i = int(id.x)
	o[i] = a[i]
	o[i].hp = 4.0
}
```

With `--target hlsl50` only `id` and `hp` reach the buffer. `pos`, `speed` and `kind` are not written at all, and nobody says a word. The HLSL is right: six `Store` calls. FXC joins stores that stand next to each other in memory into one `store_raw`, up to 16 bytes, and when they do not come in the order of their addresses it drops some. Fields written in another order than the struct has them can be lost the same way, without the copy before.

FXC also moves loads and stores past each other. A store that is in both branches of an `if` goes behind them, over a load of the same place. And of `let x = q[i].a`, `o[i].b = x`, `q[i].a = 3`, the last one can come first, so `o` gets the new value.

What helps is to put such a store alone into a `[loop]` of one round, FXC joins nothing across that. (`globallycoherent`, `/O0` and `/O3` do not help, `/Od` does, but we do not choose the flags.) So in `src/shader/naga_out.rs` each store that is not surely behind the ones before it gets one:

```
[loop] for (uint once1 = 0u; once1 < 1u; once1++) { go_o.Store(4+i*24, asuint(4.0)); }
```

Stores that go up in memory stay as they are, so a shader that writes `out[i*2]` and then `out[i*2+1]`, or one struct as a whole, has the same text as before. Of the samples that were there, eight have such a loop now, most of them one to four. If somebody wants none: make the struct in a `var` and store it once. I put that into spec/shaders.md.

I measured it with random shaders through the real FXC, whose assembly I ran and compared with the CPU: structs with usual fields, copied and then written field by field, are wrong in 392 of 4,000 on main. With branches, loops and functions it is about 110 of 1,000. Now it is none of 24,000.

`tests/shaders/stores.fdg` has all the forms. On main it fails in the FXC job. DXC and the other targets were right before.

Cheers
