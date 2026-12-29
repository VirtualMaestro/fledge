# tests/debug.sh in three steps on Windows

branch: fix-debug-limit

Hi Alex,

`tests/debug.sh --second` reaches its limit of 900 s on slow Windows machines. Today that made `windows-x64-graphics` red in three of my runs, at different programs, with nothing wrong in them. On a usual machine it takes about 650 s, and every new file in tests/ok adds to it, so your CI will meet it too.

The list of programs is split in three now instead of two. The same programs run, and the job takes as long as before.

Thanks
