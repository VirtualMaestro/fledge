# A match on an interface takes another type when two `use` lines change places

branch: fix-same-file-names
base: main

Hi Alex,

two files of one name in different folders, each with a `Circle` that implements the same interface:

```
use shape
use a/geo
use b/geo as geo2

fn kind(s: shape.Shape) -> str {
	return match s {
		geo_Circle(c) => "a"
		_ => "other"
	}
}
```

Both types want the name `geo_Circle` in a match. The file that is used first gets it, the other one becomes `geo_Circle_`. So when the two `use` lines change places, or some other file begins to use `b/geo` earlier, the program still compiles, but the arm now takes the Circle of b/geo. Nothing says so.

Now files of one name have as much of their path in front as tells them apart: `a_geo_Circle` and `b_geo_Circle`. These are the names that the header of a library already gives such types. A type whose file name is not used twice keeps its name, `round_Circle` as in the spec. Code that has `geo_Circle` for one of two such types gets FDG0005 with the new names.

It is a few lines in src/iface.rs and a sentence in spec/interfaces.md. Test: a new part of `tests/iface_files.sh`, with the `use` lines in both orders.

I found it while I wrote a generator for programs of several files whose types, functions, globals and interfaces share names. It compares them with the same program in one file with unique names: 1,600 programs in the machine code and the interpreter and 360 more through C, and no other difference.

Cheers
