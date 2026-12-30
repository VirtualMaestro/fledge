# fs.remove(dir+"/"+name) removes the whole folder when name starts with a zero byte

branch: fix-zero-in-path
base: main

Hi Alex,

```
use fs

fn work(name: str) -> ! {              // a name from a user, for example %00.png in a URL
	fs.make_dir("up/keep")?
	fs.remove("up/"+name)?         // removes up/ with everything in it
	fs.write("notes"+name, "x")?   // writes the file `notes`
	print(fs.exists("notes"+name)) // true
}

fn main() {
	if let _ = work(chr(0)+".png") {} else e { print(e) }
}
```

C reads a path up to its first zero byte, so another file is used than the one the program names. A check like "the name must end in .png" does not help. `read_file` and `write_file` refuse such a path already, and `process.run` refuses such an argument, but the modules that open files did not.

Now it is an error in `fs`, `image`, `audio`, `csv.open`, `log.to_file`, `process.cd`, `sqlite.open` and `zip` (also for the names inside an archive). `fs.exists`, `is_dir` and `is_link` give false.

In `fs` a small function `core.whole` turns such a path into `""`, which is never there, so every function fails in its usual way. `fs.lock` and `fs.set_mode` in your other branches need the same: `core.whole(path)` in place of `path`. There is no conflict with those branches.

`tests/ok/zero_in_path.fdg` calls all of them with five such paths and looks that nothing in the folder changed.

Thanks
