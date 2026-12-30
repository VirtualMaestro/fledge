# One runtime error in a handler leaves the SQLite database locked for other programs

branch: fix-streams-left
base: main

Hi Alex,

```
fn page(db: sqlite.Db, r: http.Request) -> http.Response! {
	var n = 0
	for row in sqlite.query(db, "select v from t", [])? {
		n += [1, 2][r.path=="/bad" ? 2 : 0]
	}
	return http.text(200, str(n))
}
```

A request to `/bad` gives FDG1001 and status 500, and the server goes on, which is right. But the loop never stopped its query. From then on every other program, and every other connection, gets "sqlite: database is locked" when it writes to this file, until the server ends. A `drop table` in the server itself fails too.

`fs.lines`, `fs.files` and `csv.open` have the same trouble with files: each such error leaves one open, and after about a thousand (the usual limit on Linux) the server can open nothing more.

Postgres does this right already, and databases and `http.Stream` are closed by `tn_work_own` when the work is over. So I used the same for these four. A file is closed at the end of the task or handler, however it ends, as its `ptr` cannot leave the task. A query is ended only after a runtime error, since a task may hand its `Rows` to another one. If another one reads them already, the query goes on as before; if it only begins later, its loop fails with the reason. If someone else is in the database at that moment, whoever enters it next ends the query, so nobody waits.

Calls into a library (`build --lib`) are not work in this sense, and a stream may live in a global between them, so nothing changes there.

Test: a new part of `tests/stream.sh`: a query that changes hands, and a server with 150 failing requests for each kind and at most 100 open files. spec/streams.md has two new lines. I also ran 8 clients at once with failing queries, transactions and own connections under the address and thread sanitizers, all clean.

It does not need #170, but a query that does not open still crashes without it, so please take that one first.

Cheers
