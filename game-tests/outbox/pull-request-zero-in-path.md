# A zero byte in a path, URL or command cuts it: fs.remove(dir+"/"+name) can remove the whole folder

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

C reads a text up to its first zero byte, so another file is used than the one the program names. A check like "the name must end in .png" does not help. The same with an address from a user: `http.get("http://127.0.0.1/secret"+chr(0)+".example.com")` passes `ends_with(url, ".example.com")` and fetches `/secret` from this machine. `read_file` and `write_file` refuse such a path already, and `process.run` refuses such an argument, but most modules that give a text to C did not.

Now it is an error with a clear message:

- paths in `fs`, `image`, `audio`, `csv.open`, `log.to_file`, `process.cd`, `sqlite.open` and `zip` (also the names inside an archive), and the PEM files of `http` and `websocket`; `fs.exists`, `is_dir` and `is_link` give false,
- the command of `process.run` and `pipe`,
- the URL, method and headers of the `http` client, and the URL of `websocket.connect`,
- the server of `mail`, SQL of `sqlite`, the URL of `postgres`.

In `fs` a small function `core.whole` turns such a path into `""`, which is never there, so every function fails in its usual way. `fs.lock` and `fs.set_mode` in your other branches need the same: `core.whole(path)` in place of `path`. There is no conflict with those branches.

Tests: `tests/ok/zero_in_path.fdg` calls all of `fs` with five such paths and looks that nothing in the folder changed, `tests/net/ok/zero_in_name_test.fdg` has the rest. I had no PostgreSQL server here, so that one line is not tested.

Thanks
