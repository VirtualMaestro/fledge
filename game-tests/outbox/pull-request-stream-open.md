# `for line in fs.lines(path)?` crashes when the file is not there

branch: fix-stream-open
base: main

Hi Alex,

```
use fs

fn count(path: str) -> int! {
	var n = 0
	for line in fs.lines(path)? { n += len(line) }
	return n
}

fn main() {
	match count("missing.txt") {
		ok(n) => print(n)
		err(e) => print("error:", e)
	}
}
```

This gives FDG1033 (bad memory access) in every mode and not "error: fs: cannot read missing.txt". The same happens with `sqlite.query(...)?`, `csv.open(...)?` and every other stream with a `stop`, in any function that returns a `T!`. A server whose handler reads a file this way goes down with the first file that is missing. In `main` itself it is fine, because the `?` ends the program there.

`conc::stream` puts `stop(q)` before each way out of the loop. The `let` that makes `q` was among the statements it went through, so its own `?` got a `stop(q)` too, with a `q` that has no value yet. Now that `let` is left out.

Test: `tests/ok/stream_open.fdg`. It counts the opens and stops, also with one loop in another, where the outer stream still must be stopped when the inner one does not open. On main it crashes.

I think this one is worth taking before 1.0: it is small and the program is the usual way to read a file.

Cheers
