# log: a line break in a message or a field does not make a second line

Hi Alex,
the page of `log` says that each message is one line, but in text mode a line break goes out as it is:

```
log.info("login failed for "+name)     // name = "x\n2026-01-01T00:00:00.000Z ERROR disk full"
log.with(log.Warn, "slow", {"path": "a\nb"})
```

The first call writes two lines, and the second one looks like a real message. A value with a line break isn't quoted either, though one with a space is. JSON lines are fine.

With this change a value with a line break is quoted as in JSON, and in the text and the keys a line break is written as `\n`. Other control characters are handled the same way, except the tab, which stays as it is. Everything else looks as before.

There is a test in `tests/ok/std_log.fdg`, and the page says it now.

The new test fails on the old compiler and passes with the change, with `fledge test` and with `--interpret`. All of `tests/ok`, the std tests, agents, spec, fmt and repo pass too, on Linux x64, in a build that also had my interface and json changes. I did not run macOS or Windows.

Cheers
