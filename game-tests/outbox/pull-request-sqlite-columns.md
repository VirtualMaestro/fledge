# sqlite: the columns of a statement are those of its tables now

Hi Alex,

A small one in sqlite:

```
sqlite.run(db, "create table t(a int); insert into t values(1)", [])?
print(len(sqlite.rows(db, "select * from t", [])?[0]))              // 1
sqlite.run(db, "alter table t add column b int default 2", [])?
print(len(sqlite.rows(db, "select * from t", [])?[0]))              // 1, should be 2
```

The statement is kept from the first call. SQLite prepares it again by itself when the table has changed, but only in the first `sqlite3_step`, and `rows` and `query` counted the columns before that. After `drop column` it is the other way round: the row has a Null too many. `columns` gave the old names as well.

Now the columns are counted after the step, and `columns` prepares its statement anew. There is a test in `tests/data/sqlite_test.fdg`, which fails without the change.

On Linux x64 `tests/data.sh` passes, together with the change to postgres that I'm sending next to this one (they share no file). Nothing ran on macOS or Windows.

Cheers
