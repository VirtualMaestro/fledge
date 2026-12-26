# postgres: a transaction that is gone is an error, not a commit

Hi Alex,

I tried the postgres module against a real server (PostgreSQL 16 on Ubuntu 24.04) and found a few places where it says ok and the data tells another story. The first two are the serious ones.

**A lost connection inside a transaction.**

```
postgres.begin(db)?
postgres.run(db, "insert into u(n) values(1)", [])?
// the server closes the connection here
postgres.run(db, "insert into u(n) values(2)", [])   // error, right
postgres.run(db, "insert into u(n) values(3)", [])   // ok
postgres.rollback(db)?                               // ok
```

After that row 3 is in the table. The second insert opened a new connection, where no transaction was open, so it was kept, and `rollback` had nothing to roll back. Now every call fails until `rollback`, and `commit` fails too.

**commit after a failed statement gave ok.** The server answers COMMIT with a rollback then, and doesn't call it an error. So a program that missed the first error was told that everything is saved. `commit` now looks at the answer and fails. It also fails without a `begin`, as sqlite does.

The rest:

- **A changed table.** After `alter table t add column ..`, a `select * from t` that had run before failed with "cached plan must not change result type", on that connection for ever. It is now prepared again and run once more. Inside a transaction the server has already ended it, so there the first call fails, and so does the first `query`. The next one works.
- **Zero bytes.** `Text("a\0b")` was saved as `a`, and SQL was cut the same way: `"delete from t\0 where .."` would delete everything. Both are errors now. A Blob still takes them.
- **`rows_many` after `query`** on the same connection failed with an empty message when the first answer had more than 64 rows. Before libpq 17 every row comes as a part of its own, and `pq_join` had room for 64 parts. Your own test `rows_many` fails here for that reason, with the libpq 16 of Ubuntu 24.04. With libpq 17 the limit should be 64 * 256 = 16384 rows, but I didn't have one to try.

One question: `postgres.rollback` without a `begin` still gives ok, unlike sqlite. I left it, because people write it after a failed `commit`. Tell me if you'd rather have an error.

`spec/modules/postgres.md` says all this now, and also that outside a transaction `rows_many` may keep some lists when another one fails.

There are four new tests in `tests/data/postgres_test.fdg`, and `rows_many` got a case with 20000 rows. The four fail without the change. On Linux x64 all of `tests/data.sh` passes with a server, plus the spec, fmt, repo, permissions, stream, invariants and internal scripts. Nothing ran on macOS or Windows.

Cheers
