# Second round: the other pages of the spec

Compiler `3a66fcb`, Linux x64. Each case of `probes/*.txt` is a statement of a page as a small program, run with `run`,
`run --interpret` and `build --release` (`python3 probes/run.py FLEDGE FILE.txt ..`).

Compared with a reference (`probes/d.py`, `toml.py`, `fx.py` build `h.fdg` and `fx.fdg` with `--release` first):
json, csv, url, base64, hex, UTF-8, time, unicode, regex, crypto, inflate and numbers with Python, about 112,000 inputs;
TOML 4,000 documents; `fixed` 3,000 inputs; `collections` with simple models (`probes/coll.fdg`).

## Errors, each with a fix

| Find | Text |
|---|---|
| A type with two interfaces that share a function name: the call goes to the one written first | `outbox/pull-request-interface-names.md` |
| `json.read` and `config.read`: a small type out of its range stops the program | `outbox/pull-request-json-small.md` |
| `fs.copy(p, p)` empties the file and says ok; a folder into itself makes hundreds of folders | `outbox/pull-request-fs-copy.md` |
| `log`: a line break in a message makes a second line | `outbox/pull-request-log-lines.md` |
| Lines of the pages json, tools, globals, fixed and simd | `outbox/pull-request-docs-small.md` |

## Questions

`outbox/issue-spec-language.md` and `outbox/issue-spec-modules.md`.

## Not looked at

audio, com, js, llm, mobile, objc, postgres, shaders on a GPU, vk, wasm, webgl, webgpu, window; agents only read.
packages.md: versions, hashes, vendor, offline, capabilities and `internal` tried with local git repositories, no index server.

`probes/export/` is a library and a C host for export.md, `probes/embed.c` a host for embedding.md, `probes/hot.py` for
hot.md (`run --hot`, not `watch`): no difference found.
