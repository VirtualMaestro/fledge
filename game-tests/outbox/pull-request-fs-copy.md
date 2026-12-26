# fs: copy onto the same file or into itself is an error

Hi Alex,
`fs.copy` can lose data without an error. When both paths lead to the same file, the file is emptied and the call succeeds:

```
use fs

fn main() {
	fs.write("a.txt", "important")?
	fs.copy("a.txt", "./a.txt")?
	print(fs.info("a.txt")?.size)      // 0
}
```

It is the same through a link or a hard link. And a copy of a folder into itself, `fs.copy("q", "q/new")`, copies what it has just made again and again: I got about 585 nested folders before the path was too long.

Now both are errors, as with `cp`: "both are the same file" and "a folder cannot be copied into itself". Paths are compared by what they lead to and not by their text, so `..`, links and a target that isn't there yet are covered.

Things to know:

- The check for folders runs at each level, because a link inside the folder can lead back to it. In that case a part of the copy is already there when the error comes. It costs a little: 4000 empty folders took 0.24 s instead of 0.16 s.
- A target with a missing folder before `..`, like `src/missing/../../other`, is refused although the result would be outside of `src`.
- For Windows the code compares file indexes and final path names. I could only compile that part with MinGW, not run it, so please look at the Windows CI.

There are new tests in `tests/ok/std_fs.fdg` and `tests/fs_links.sh`, and the page says it.

I ran `std_fs` with `fledge test` and with `--interpret`, the fs, zip, std, permissions, package_capabilities, spec, fmt and repo tests, and the unit tests of `caps.rs`, on Linux x64. All passed. I did not run the full suite, macOS or Windows.

Cheers
