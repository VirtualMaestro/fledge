# Two tests that fail now and then in CI

branch: fix-debug-limit

Hi Alex,

`tests/debug.sh --second` reaches its limit of 900 s on slow Windows machines. Today that made `windows-x64-graphics` red in three of my runs, at different programs, with nothing wrong in them. On a usual machine it takes about 650 s, and every new file in tests/ok adds to it, so your CI will meet it too.

The list of programs is split in three now instead of two. The same programs run, and the job takes as long as before.

The other one is the test of the VS Code extension. On Linux it once stopped with "no quick fix": VS Code answered the first request for quick fixes with an empty list. The test waits for formatting on save for the same reason already, and now it asks again for the quick fix too, up to 30 s.

Thanks
