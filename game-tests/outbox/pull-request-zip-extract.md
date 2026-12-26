# zip.extract gives an error when a file cannot be written

branch: fix-zip-extract

Hi Alex,

The page of `zip` says every call can fail and returns `T!`, but `zip.extract` ends the whole program when it can't write a file. It uses `write_file`, which stops with FDG1014.

A full disk or a folder without the right to write is one way to get there. An archive from somebody else is another one, because it can hold both a file `a` and a file `a/b`:

```
use zip

fn main() {
	zip.write("w.zip", [zip.File { name: "a", data: "1" }, zip.File { name: "a/b", data: "2" }])?
	match zip.extract("w.zip", "out") {
		ok(n) => print(n)
		err(e) => print("bad archive: "+e)
	}
}
```

```
{"ok":false,"runtime_error":{"code":"FDG1014","message":"cannot write `out/a/b`: Not a directory","file":"<std>/zip/internal/core.fdg","at":"220"}}
```

A name longer than the file system allows does the same. So a small archive stops a program that unpacks it with `extract_max`, in the exact case the page describes ("data from strangers").

Now it goes through `fs.write` and comes back as an error, with the number of files like the other ones:

```
bad archive: zip: cannot write `out/a/b`: Not a directory; files written before it: 1
```

I also fed `zip` about thirty strange archives: `..` in many forms, absolute names, links, double names, wrong sizes, wrong checksums, encryption, cut files. This was the only one that got through.

The test is in `tests/data/zip_test.fdg`.

Cheers
