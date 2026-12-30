# comment for #169

One more small thing, about `fs.lock` in claude/last-1229. A handler or a task that ends with a runtime error between `fs.lock` and `fs.unlock` keeps the lock until the whole server ends:

```
fn page(r: http.Request) -> http.Response! {
	let l = fs.lock("one.lock")?
	let n = [1, 2][r.path=="/bad" ? 2 : 0]
	fs.unlock(l)
	return http.text(200, str(n))
}
```

After one request to `/bad` every later one gets "cannot lock". A `lock m { }` block and a transaction of sqlite are given back in that case, so a reader may expect the same here. A `fail` or `?` in between has the same effect, but there one can write the `unlock` oneself.

Either the lock goes back when the work ends by a runtime error, or the page says that it does not. I did not send a change, since a `Lock` may go to other tasks, so a list of the open ones would be needed, and that is your choice.
