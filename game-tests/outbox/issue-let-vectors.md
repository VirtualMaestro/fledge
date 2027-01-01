# May a vector in a `let`, a parameter or a loop variable be changed?

kind: issue

Hi Alex,

a question about vectors, since the compiler gives two answers today. With `let v = vec3(4.0)`:

| | now |
|---|---|
| `v = vec3(1.0)` | accepted |
| `v += vec3(1.0)` | FDG0007, declare it with `var` |
| `v.x = 2.0`, `v.xy = w`, `v[1] = 2.0` | accepted |

It is the same for a loop variable, a pattern variable and a parameter, except that a lane of a parameter is FDG0007 too. SPEC.md says "Parameters and loop variables are read-only. Copy into a `var` to change them", and for a `value struct` spec/values.md refuses all of this, because the change reaches nothing: `for p in ps { p = vec3(9.0) }` leaves `ps` as it is.

The reason is small: src/shader/lower.rs makes `v = w` a call of `shader_assign_vec3(v, w)` before the checker sees it, so the check of an assignment does not run.

Two ways:

1. Vectors follow the rule of `value struct`: all of it is FDG0007, with the fix `let` to `var`. I tried the first row: it is a few lines in the checker, and of all `.fdg` files in the repository only tests/ok/vector_names.fdg has such a place (I wrote that line myself). Programs that use it today would have to be changed, `fledge fix` can do it for `let`.
2. It stays allowed. Then `v += w` should work too, and spec/shaders.md should say that a variable with a vector can always be changed, as a copy of its own.

I would take the first one, as it finds real mistakes like the loop above. Which one do you want? I can send the change for either.

Thanks
