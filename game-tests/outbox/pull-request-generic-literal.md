# A wrong field in a literal that has to give a type parameter is an error, not a crash

branch: fix-generic-literal

Hi Alex,

This program passes `fledge check`, and then the compiler panics:

```
struct Pair[A] { first: A, b: int }

fn main() {
	let p = Pair { a: "x", b: 1 }
	print(p.first)
}
```

```
$ fledge check a.fdg
{"ok":true}
$ fledge run a.fdg
thread 'main' panicked at src/clif.rs:3360:49:
internal error: entered unreachable code
```

`Pair` has no field `a`. Fields with a wrong name are skipped while the literal looks for its type parameters. Then `A` stays unknown, and FDG0016 is held back because the unchecked value counts as one that already had an error. So nothing was reported at all. With `Pair[str] { a: "x", b: 1 }`, or with a wrong name for `b`, the error came as it should.

Now it is the usual FDG0005, with the fix when the name is a typo:

```
Pair has no field `a`
```

When all the names are right and the type is still unknown, it is FDG0016 as before. Two tests in `tests/fix.sh`.

Cheers
