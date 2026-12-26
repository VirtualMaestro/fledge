# json: a small type out of its range is an error value, not the end of the program

Hi Alex,
`json.read` is meant to give an error for a number that doesn't fit, and it does for int, long and u64. For the small types it stops the whole program:

```
use json
struct Pixel { r: u8 }

fn main() {
	if let p = json.read(Pixel, "{\"r\": 256}") { print(p.r) } else e { print(e) }
}
```

gives `FDG1017: 256 does not fit in u8` instead of printing the error. The same happens with i8, i16, u16 and u32, in fields, arrays, maps and enums, and through `config.read`. So one wrong number in a file or a request can't be handled with `??` or `if let`.

`int_in` and `long_in` in `std/json.fdg` set the error correctly, but then return the number that is out of range, and the generated reader stores it with `u8(x)`. Now they return `lo` after the error, which is what `reflect.decode` already does. The message becomes `json: 256 is out of range 0..255 at line 1, column 10`.

The new test in `tests/ok/std_json.fdg` covers each small type at both ends of its range.

I ran the new test with `fledge test` and with `--interpret`, and the std, data, dec_fuzz, snapshot, contracts, spec, fmt and repo tests on Linux x64, all passed. All of `tests/ok` passes too, in a build that also had my interface and log changes. I did not run macOS or Windows.

Cheers
