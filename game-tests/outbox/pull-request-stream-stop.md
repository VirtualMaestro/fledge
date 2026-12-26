# streams: an error stops the stream of sum, map, count... anywhere in an expression

branch: fix-stream-stop

Hi Alex,

`sum(fs.lines(path)?, l => num(l)?)` closes the file when `num` fails, as spec/streams.md says, but only when the call stands alone after `=` or `return`. Inside a bigger expression the file stays open:

```
use fs

fn num(s: str) -> int! {
	if s=="x" { fail("not a number") }
	return int(s)
}

fn total(path: str) -> long! {
	return 1+sum(fs.lines(path)?, l => num(l)?)
}

fn main() {
	write_file("numbers.txt", "1\nx\n3\n")
	var last = ""
	for i in 0..5000 {
		if let t = total("numbers.txt") { print(t) } else e {
			if e!=last { print(i, e) }
			last = e
		}
	}
}
```

```
0 not a number
1021 fs: cannot read numbers.txt: Too many open files
```

It is the same for `int(sum(..))`, `if all(..)`, `while any(..)`, `[count(..)]`, a field of a struct literal, `match count(..)`, `assert`, and `sum` inside `sum`, and also when the stream itself ends with an error (`ended`). All modes do the same, `--interpret` too.

`conc::lower` puts the `stop` before each `return` out of the loop, but it skips functions that have nothing to lower, and its search looks at a `match` only when it is the whole right side of a statement. The loop that the checker makes for `sum` stands in a `match` that can be anywhere. Now the search looks there as well.

The test is in `tests/ok/stream_loop.fdg`.

Cheers
