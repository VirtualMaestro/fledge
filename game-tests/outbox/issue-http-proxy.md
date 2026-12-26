# http: with `https_proxy` set, `http.get` in a handler blocks the server thread, even for `no_proxy` hosts

Hi Alex,
I found a case where a server works on one machine and hangs on another, just because of an environment variable. Here is a handler that asks its own server, with one thread:

```
use http
use time

fn answer(r: http.Request) -> http.Response {
	if r.path=="/inner" { return http.text(200, "inner") }
	let a = http.get("http://127.0.0.1:"+http.query(r, "port")+"/inner")
	if let ok = a { return http.text(200, "got "+ok.body) } else e { return http.text(502, str(e)) }
}

fn main() {
	let o = http.options()
	o.threads = 1
	if let s = http.start_with(0, o, answer) {
		let from = time.now()
		if let r = http.get($"http://127.0.0.1:{s.port}/outer?port={s.port}") { print($"{r.status} {r.body}") } else e { print($"error {e}") }
		print($"{int(time.now()-from)} ms")
		http.stop(s)
	} else e { print(str(e)) }
}
```

```
env -u https_proxy -u HTTPS_PROXY ./app                       # 200 got inner, 1 ms
FLEDGE_HTTP_LIBCURL=1 ./app                                   # timeout after 30 s
https_proxy=http://127.0.0.1:9 no_proxy=127.0.0.1 ./app       # timeout after 30 s
```

Other clients of that thread wait too. With `tests/net/waits.fdg` and one thread, an unrelated request took 29 s instead of 0.3 ms.

I know that a request through libcurl holds the thread, `spec/concurrency.md` says so. What surprised me is how easy it is to get there. `hc_mine` in `std/http.c` hands every request to libcurl as soon as any proxy variable is set, so `https_proxy` also counts for plain `http://` URLs, and `no_proxy` is not checked. These variables are often set in company networks, CI and containers.

What do you think about these:
1. `hc_mine` only looks at the variable for the URL's scheme (and `all_proxy`), and keeps `no_proxy` hosts in your own client.
2. `spec/modules/http.md` mentions that a request through libcurl holds its thread, with a pointer to `FLEDGE_HTTP_THREADS`.

If 1 sounds right to you, I can send a PR. https on Windows always goes through libcurl, so it probably has the same problem without any variable, but I haven't tested that.

Tested on 6ad4602, Linux x64.

Thanks
