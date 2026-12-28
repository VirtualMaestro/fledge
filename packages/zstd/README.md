# zstd

Reads and writes data in the format of [zstd](https://github.com/facebook/zstd), in [Fledge](https://github.com/chromealex/fledge)
alone: no library, no capabilities. Written from the format's description, RFC 8878.

```fdg
use zstd

fn main() {
	let packed = zstd.encode(read_file("log.txt"), 3)
	match zstd.decode(packed, 100_000_000) {
		ok(text) => print(len(text))
		err(e) => print(e)
	}
}
```

| Call | Result |
|---|---|
| `zstd.decode(data, limit)` | `str!`: everything, frames after each other joined |
| `zstd.encode(data, effort)` | data in one frame, with its size and a checksum; effort 1 is quick, 9 makes the least |
| `zstd.bytes(data, limit)` | the same as `[u8]!` |
| `zstd.decode_into(data, out)` | the same into the `[u8]` out that is there already, which is the quickest; how many bytes it made |
| `xxhash.xxh64(b, from, to, seed)` (`use zstd/xxhash`) | the checksum of bytes that zstd uses, as u64 |

- `limit`: more output than this many bytes is an error; 0 is no limit. Set one for data from strangers.
- Wrong data gives an error, never wrong output without one, as far as the format allows to see it: frames may carry a
  checksum, and then it is checked. Some broken streams that the C library lets pass are errors here.
- Not there: dictionaries, data in pieces.
- Reading makes 450 to 750 MB/s in a release build on a Linux server where the C library makes 750 to 1300: 1.5 to 1.8 times
  the time of C. `fledge test` and `fledge run` are slower.
- Writing gives about the sizes of levels 1 to 12 of the C library, but takes 5 to 30 times as long: 70 to 95 MB/s
  with effort 1, 30 to 55 with 3, 3 to 12 with 7.

Run `fledge test zstd.fdg` to check the package. MIT license.
