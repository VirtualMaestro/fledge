(comment in the issue "f16 on the CPU: not rounded after an option, `??` or a generic function, unknown in maps and enums")

One more place, from #175: `json.read` rounds the lanes of a `half2` now, but a plain `f16` field, item or option gets the number as it stands in the text:

```
use json

struct A { s: f16, v: half2 }

fn main() {
	if let a = json.read(A, "{\"s\":0.1,\"v\":{\"x\":0.1,\"y\":0}}") {
		print(a.s, a.v.x, a.s==f16(0.1)) // 0.1 0.0999755859375 false
	}
}
```

The cause is the one above: the code that `json.read` makes sees an f64 there. It is nothing for 1.0 either, I only write it down here so that it is in one place.
