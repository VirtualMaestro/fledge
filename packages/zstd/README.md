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
- Reading makes 650 to 750 MB/s in a release build on a Linux server where the C library makes 950 to 1000: 1.35 times the time
  of C for text, 1.5 to 1.8 times for small files. `fledge test` and `fledge run` are slower.
- Writing the same text of 16 MB took, for files of about one size, 1.2 to 2.2 times as long as the C library:

| effort | bytes | time | the nearest level of C |
|---|---|---|---|
| 1 | 3327271 | 155 ms | 3: 3056105, 80 ms |
| 2 | 2718024 | 210 ms | 5: 2776965, 130 ms |
| 4 | 2413419 | 400 ms | |
| 6 | 2376330 | 620 ms | 9: 2375501, 320 ms |
| 7 | 2351521 | 950 ms | 12: 2346462, 700 ms |
| 8 | 2334157 | 1.6 s | |

Run `fledge test zstd.fdg` to check the package. MIT license.
