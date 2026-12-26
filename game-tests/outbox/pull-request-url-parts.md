# url: the host cannot change on the way through build, a second @ is an error

branch: fix-url-parts

Hi Alex,

I compared `url` with RFC 3986 and with the URL parser of Node (about 2500 references through `url.resolve`). `resolve` agrees everywhere. Around the host there are a few cases where `url` and the rest of the world mean different things:

1. `url.build` glues a path without `/` to the host:

```
let u = url.parse("http://good.com")?
u.path = "evil"
print(url.build(u))        // http://good.comevil
```

   With a host the path has to begin with `/` (RFC 3986, 3.3), so `build` adds it now.

2. Without a host, a path that begins with `//` becomes one. `url.resolve("a:/b", "/.//c")` gives `a://c`, where `c` is the host. Now it is `a:/.//c`, as browsers write it.

3. `http://a@b@c/` gives the host `b@c`, while `http.get`, curl and browsers connect to `c`. A program that checks `u.host` before it opens the address checks the wrong name. An `@` there must be `%40`, so this is an error now: `url: a second @ before the host; write it as %40`.

4. `http:///x` was taken, and `build` made `http:/x` of it, which a browser reads as `http://x`. For `http`, `https`, `ws` and `wss` a missing host is an error now. `file:///x` works as before.

The page said that `path`, `query` and `fragment` stay percent-encoded. `user` and `password` do too, so I added them there. The test is in `tests/ok/url_test.fdg`.

Cheers
