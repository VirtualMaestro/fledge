# The Install section of README.md once archives are published

1.0 is a git tag without downloads (the owner, 21 Dec 2026), so README.md says how to build from source. When a GitHub release with
archives is published, this text goes before that, and `DOWNLOADS` in tools/site.py becomes True.

macOS (arm64, x64) and Linux (x64, arm64):

```
curl -fsSL https://raw.githubusercontent.com/chromealex/fledge/main/install.sh | sh
```

Windows (x64, arm64; PowerShell):

```
irm https://raw.githubusercontent.com/chromealex/fledge/main/install.ps1 | iex
```

Homebrew: packaging/homebrew/fledge.rb (a formula for a tap). Or download an archive from
[GitHub releases](https://github.com/chromealex/fledge/releases) and put `fledge` on your PATH: it
carries the runtime and the standard modules. `fledge-interp`, beside it or in `../libexec`, is optional: `fledge run --interpret`
starts it by itself and takes less memory.

The installers put `fledge` in `~/.fledge/bin` (`%USERPROFILE%\.fledge\bin`), check the SHA-256 of the download and
say how to add it to PATH. `sh -s -- --prefix DIR --version 1.0.0` (or `FLEDGE_INSTALL`, `FLEDGE_VERSION`) picks
another folder or release. Check with `fledge --version`. `fledge build` needs a C compiler: clang or gcc
(`xcode-select --install` on macOS, `apt install clang` on Debian and Ubuntu), MinGW-w64 gcc on Windows (MSYS2 or
winlibs). `check`, `fix`, `test` and `run` need nothing else. Changes: CHANGELOG.md.
