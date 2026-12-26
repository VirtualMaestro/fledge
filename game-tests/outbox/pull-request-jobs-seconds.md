# jobs: a time that is too far away does not run at once

branch: fix-jobs-seconds

Hi Alex,

`jobs.after(seconds, task)` with a very large number runs the task at once:

```
use jobs

fn never() {
	print("ran")
}

fn main() {
	jobs.after(1e300, never)      // also 1.0/0.0, and 1e10
	jobs.wait()                   // prints "ran" immediately
}
```

The seconds are turned into nanoseconds in an `int64_t`, and everything above about 9.2e9 seconds doesn't fit there. Infinity is a natural way to write "never", so it can happen without a typo. Now the time is limited to 126 years.

The second thing is `jobs.every(0.0, task)`, or a negative number: it ran the task once and then never again, and `jobs.wait()` returned. A setting such as `interval = 0` gives that without any message. I made it stop with FDG1008, as `random` does for arguments out of range. If you'd rather have it mean "as often as possible", tell me and I'll change it.

The page also says now that `every` runs at most 1000 times a second. That limit was in the code already.

The test is in `tests/net/ok/jobs_test.fdg`.

Cheers
