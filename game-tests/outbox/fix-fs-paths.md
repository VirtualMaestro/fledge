branch: fix-fs-paths
base: claude/next-1229 (main once #175 is merged)

# fs.set_mode and fs.lock: a path with a zero byte is an error

Hi Alex,

Two small things on top of #175, both from your new `fs.set_mode` meeting my #165:

- `fs.set_mode` and `fs.lock` give their path to C as it is, so C reads it up to its first zero byte. `fs.set_mode("a"+chr(0)+"x", 256)` made the file `a` read-only and gave no error, and `fs.lock("b"+chr(0)+"x")` locked `b`. Now both are errors, as in the other functions of `fs`.
- tests/growth.sh is red in the CI of #175 on macOS: tests/growth.py had no arguments for `fs.set_mode` and called it with a file that is not there. It makes the file first now.

tests/ok/zero_in_path.fdg has the two functions too and fails on #175. I ran the case of growth.py on Linux, where it is flat.

Cheers
