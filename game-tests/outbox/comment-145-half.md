# comment on #145

Hi Alex,

I ran random types with vectors and matrices through json.write, pretty, read (also of broken texts), reflect.encode and decode, and compared them with the same types built from plain value structs, in run, --interpret and --release. 39 types with vec, ivec, uvec and mat gave the same everywhere, bvec too.

Only half2, half3 and half4 do not work yet when they are read:

```
use json

struct Body {
	speed: half2
}

fn main() {
	match json.read(Body, "{\"speed\":{\"x\":1,\"y\":0.5}}") {
		ok(b) => print(json.write(b))
		err(e) => print(e)
	}
}
```

```
FDG0006 arguments of a vector are numbers and vectors   return half2(f0, f1)   <std>/json and reflect, made for this program
```

reflect.decode has the same. The lowering does not know the type of `f0` and wants an f16 there. This in `make()` of src/derive.rs repairs both, and it also rounds what the text holds:

```rust
let vals: Vec<String> = fields.iter().map(|f| if v.starts_with("half") { format!("f16(float({}))", f.1) } else { f.1.clone() }).collect();
```

A field of type `f16` is read without rounding: `"a":0.1` gives 0.1 and not 0.0999755859375. derive.rs sees an f64 there, so that belongs to #147.

Cheers
