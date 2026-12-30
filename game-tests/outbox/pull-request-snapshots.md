# snap: a change behind a zero byte is not seen, and \r\n in the file fails every snapshot

branch: fix-snapshots
base: main

Hi Alex,

two faults of `snap(name, x)`:

**A text with a zero byte.** This test passes for any n:

```
struct Part {
	s: str
	n: int
}

test "t" {
	snap("part", Part { s: "x"+chr(0)+"y", n: 1 })
}
```

The file only has `Part { s: "x`, and only that much is compared. The snapshot kept its texts as C strings. Now it keeps their length.

**A checkout on Windows.** Git for Windows writes text files with `\r\n` unless told otherwise, and then every snapshot of such a checkout fails:

```
"diff":["@@ 1","-a\u000d","-b\u000d","-\u000d","+a","+b"]
```

The header lines already allowed a `\r`, the texts did not. Now the first line of the file (the comment) tells: when it ends with `\r\n`, every line of the file does, and the `\r` are left out. A `\r\n` in a text of a file with normal lines stays part of the text. `--update` writes `\n` as before.

`tests/snapshot.sh` checks both, in `test` and `test --interpret`.

Cheers
