# http: `https_proxy` in the environment makes `http.get` in a handler hold the server thread, also for `no_proxy` hosts

Commit `3a66fcb`, Linux x64. `tests/net/waits.fdg` shows it too.

## What happens

```
// A handler that asks its own server, with one thread. Usage: http_libcurl; prints the answer and the time.
use http
use time

var port = 0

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

A handler calls `http.get` on its own server, which has one thread.

```
fledge build --release http_libcurl.fdg -o http_libcurl
env -u https_proxy -u HTTPS_PROXY ./http_libcurl                            # 200 got inner
FLEDGE_HTTP_LIBCURL=1 ./http_libcurl                                        # error after 30 s
https_proxy=http://127.0.0.1:9 no_proxy=127.0.0.1 ./http_libcurl            # error after 30 s
```

Expected: `200 got inner` in some milliseconds each time. Got: with libcurl the request ends with "Operation timed out
after 30002 milliseconds".

With `waits.fdg PORT 1` another client that asks for `/x` in that time also waits: 29.0 s, against 0.3 ms
without libcurl. With two threads and one request at a time the answer comes in 6 to 15 ms.

## Is it a known limit?

The first half is: spec/concurrency.md, "Threads of the HTTP server", says that a handler keeps the thread while it
"uses libcurl".

Not written down is how easily a program gets there. `hc_mine` (std/http.c) gives every request to libcurl when any of
`http_proxy`, `https_proxy` or `all_proxy` is set:

- `https_proxy` also counts for `http://` URLs, for which libcurl then uses no proxy;
- `no_proxy` is not looked at, so requests to `127.0.0.1` go through libcurl too.

Company networks, CI and containers often set these variables. The same server then works on one machine and stops on
another.

## Question

Should a proxy variable of another scheme, or for a host in `no_proxy`, send a request through libcurl? If not, 1 below is a small
change and I can send a pull request.

## Proposals

1. In `hc_mine`, ask only the variable of the scheme (and `all_proxy`), and keep hosts of `no_proxy` in the own client.
2. Say in spec/modules/http.md, where it lists what goes through libcurl, that such a request holds its thread, with a
   link to spec/concurrency.md and `FLEDGE_HTTP_THREADS`.
3. Later: wait for libcurl through its multi interface, so that the coroutine can leave the thread.

On Windows every https request goes through libcurl (spec/modules/http.md), so it should be affected without any variable.
That was not tested.
