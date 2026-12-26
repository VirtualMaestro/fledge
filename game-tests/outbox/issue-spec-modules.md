# Standard modules: small things the pages don't say

Hi Alex,
I compared json, csv, url, base64, hex, time, regex, unicode, crypto, inflate and the number parsing with Python on about 110,000 random inputs, the TOML of `config` on 4,000 documents, `fixed` with exact arithmetic on 3,000 inputs, and `collections` with simple models. I found no wrong result for valid input, except the range of small types in json, which has its own PR. What is left are questions:

1. **f32 in `json.read`.** `1e300` for an `f32` field gives `inf`, which `json.write` then writes as `null`. For f64, `1e999` is an error. Should an f32 that is too large be an error too?
2. **TOML that isn't valid.** `config.parse_toml` takes `mode = 0755` as 755, `1__0`, `_1`, `5.`, and the table `[a]` twice (the keys are joined). TOML 1.0 refuses all of them. The first one can hurt: somebody means octal and gets 755. Is it meant to be lenient? Then the page could say it.
3. **`snap` and `allow`.** In a program with only `allow read:./d`, `snap("a", x)` still writes `__snapshots__/FILE.snap`. `permissions.md` says a program may do only what it names. Should it need `write`, or is it an exception to write down?
4. **`fledge eval` and quotes.** `fledge eval '["a\"b"]'` prints `["a"b"]`. The page says arrays print as they are written in Fledge, so I expected `\"`.
5. **`image`.** `image.new(-1, 5, 0)` gives a picture with width -1 instead of stopping, and `image.get(img, img.width, 0)` gives the first pixel of the next row (further outside it is FDG1001). The page says neither.
6. **`memory.md` on long texts.** "Replaced values" says that texts of more than 4 KB are not freed when a loop replaces them, "Limits" says that texts of more than 64 KB are freed only at exit. What I measured: `d.t = base+str(i)` is flat up to 4 KB and grows from there on (10,000 rounds of 10 KB: 101 MB, in all modes), while a local `let t = read_file(..)` of 200 KB is flat. So the line under "Limits" seems too strict for locals and too loose for fields.
7. **`zip.extract` over its own archive.** If `a.zip` has an entry named `a.zip` and is extracted into its own folder, the entry replaces the archive while it is being read. The call stops with "the archive is damaged", and the other entries are lost. Should such an entry be refused?
8. **`fs.rename` of a link onto its own file.** After `echo keep > f; ln -s f s`, `fs.rename("s", "f")` leaves only a link `f -> f`, and the content is gone. That is what `rename(2)` does, while `mv` refuses it. Is the plain system call what you want here?
9. **`fledge test --only`.** `--only FILE:LINE` with a line where no test starts gives `"ok":true,"passed":0` and exit code 0. With `--filter` and `--in` "nothing was tested" is FDG0031 and exit code 2. Is the difference meant for `verify`?

Tested on Linux x64 with 3a66fcb.

Thanks
