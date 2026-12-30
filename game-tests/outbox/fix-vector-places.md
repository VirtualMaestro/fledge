# `made().x = 1.0` of a vector stops the compiler, and `for p in ps { p.x = 1.0 }` changes the array in `--interpret` only

branch: fix-vector-places
base: main

Hi Alex,
two things about vectors as places.

**A vector that nothing holds.** `check` takes these, and then `run` and `build` panic ("not a place" in `clif.rs`), while `--interpret` and `--release` run on:

```
made().x = 3.0                     // fn made() -> vec3
(hit ? a : b).x = 3.0
freeze(v).x = 3.0
```

Now they are FDG0007, with the message that a `value struct` has there already: "vec3 here is a value that is not stored anywhere, so changing it changes nothing; store it in a `var` first". The same for `made().xy = ..`, `made()[0] = ..` and a vector in a `value struct` that a function returns. `made().pos.x = 1.0` of a plain `struct` stays right.

**The names of loops and patterns.**

```
let ps = [vec3(1.0)]
for p in ps { p.x = 7.0 }
print(ps[0].x)      // run and --release: 1.0, --interpret: 7.0
```

Compiled code gives `p` a place of its own, the interpreter used the item itself. The same for `if let q = goal { q.x = .. }`, for the names in a `match` arm, for `p = vec3(9.0)`, and for `for b in bodies { b.pos.x = .. }` where `Body` is a `value struct`. The other way round it was the same: a block that changes the array and only reads `p`.

```
for p in ps { ps[0].x = 77.0 ; print(p.x) }     // run and --release: 1.0, --interpret: 77.0
```

The interpreter makes a copy in both cases now: when the block changes the name, and when it may change the array (a store that is not into a variable, or a call of a function that changes something, by `changes()` in values.rs). A loop that only computes costs the same as before.

The tests are `tests/ok/vector_names.fdg` and a few lines in `tests/value_structs.sh`. It merges with #151 without a conflict, and I ran both tests with the two together.

A question. FDG0007 says that a `let`, a parameter and a loop variable cannot be changed. For vectors these pass: `let v = vec3(1.0)` and then `v = vec3(2.0)`, `v = ..` of a parameter, and `for p in ps { p.x = 7.0 }`, which changes nothing that anybody sees. For a `value struct` the last one is an error, and spec/values.md explains why. Is that on purpose for vectors? I left it alone, because an error there would refuse programs that work today. If you want it, I can send it, for the loop variable alone or for all three.

Cheers
