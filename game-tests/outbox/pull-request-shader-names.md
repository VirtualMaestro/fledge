# shader_set_int(s, at, v) of a program crashes the compiler, shader_copy_x(s) gives a wrong value

branch: fix-shader-names
base: main

Hi Alex,

names like these are what most renderers have:

```
struct Shader {
	id: int
}

fn shader_set_int(s: Shader, at: int, v: int) {
	print(s.id, at, v)
}

fn shader_copy_next(s: Shader) -> Shader = Shader { id: s.id+1 }

fn main() {
	let s = Shader { id: 3 }
	print(shader_copy_next(s).id) // prints 3
	shader_set_int(s, 1, 2)       // panics in src/clif.rs:3122
}
```

`run` and `build --release` panic on `shader_set_int`, and without that line print 3 instead of 4 for `shader_copy_next`. `--interpret` is right. The backends know the functions of the shader prelude by their names: `shader_set_`, `shader_put_`, `shader_assign_` and `shader_copy_` with a value struct first mean a change of a vector in place. A struct with only an `id` that nobody changes is a value too, so this is easy to hit.

In a shader every function called `shader_...` was taken for one of the prelude. `fn shader_light(n: vec3) -> f32` in a fragment shader gave an internal error for WGSL, SPIR-V and HLSL, and for Metal a wrong line without an error: `float3(1.0f, 0.5f, 0.2f) * /*light*/`.

After all checks the front end now gives such functions of a program another name inside the compiler (`Shader_set_int`). That way I did not have to touch the about 50 places that look at the name. Errors, `outline` and `rename` still see the name from the source; it shows only in the code for the GPU and in a debugger. Entry points and exported functions keep their names.

Also, two files could not both have a function `shader_x` ("already defined"), because names of the prelude are looked up in all files. They can now.

Tests: `tests/ok/shader_names.fdg`, `tests/shaders/names.fdg` and two files in `tests/modules.sh`. A program that defines exactly a function of the prelude that it needs itself (`shader_set_vec3_1` next to `v.x = 1.0`) still gets "already defined".

Cheers
