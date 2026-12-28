#!/bin/bash
# Standard module terminal: keys read from a pipe, escapes written to stdout, colours off without a terminal.
# Usage: tests/terminal.sh [path to fledge]
unset NO_COLOR FORCE_COLOR
here=$(realpath "$(dirname "$0")")
fledge=$(realpath "${1:-$here/../target/release/fledge}")
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
bad=0
fail() { echo "FAIL $*"; bad=1; }
esc=$'\x1b'
keys=$(printf 'ab\x1b[A\x1b[B\x1b[C\x1b[D\r\t\x7f \x03\x1b[3~\x1bOP\xc3\xa9Z\x1ba\x1b\xc3\xa9\x1b\r\x1b\x01\x1c\x1b\x1f\x1b[11~\x1b[14~\x1b[[B\x1b[1;5P\x1b[3;5~\x1b[1;2A\x1b[99~\x1b\x1b[A\x1b')
want=$(printf 'false\na,b,up,down,right,left,enter,tab,backspace,space,ctrl+c,delete,f1,\xc3\xa9,Z,alt+a,alt+\xc3\xa9,alt+enter,alt+ctrl+a,unknown,unknown,f1,f4,f2,f1,delete,up,unknown,escape,up,escape\n%s[4;3Hx%s[2K\r\nplain' "$esc" "$esc")
cd "$here/media" || exit 1
for mode in run build release; do
    case $mode in
    run) out=$(printf '%s' "$keys" | NO_COLOR= "$fledge" run keys.fdg) ;;
    build) "$fledge" build keys.fdg -o "$dir/keys" >/dev/null && out=$(printf '%s' "$keys" | "$dir/keys") ;;
    release) "$fledge" build --release keys.fdg -o "$dir/keysr" >/dev/null && out=$(printf '%s' "$keys" | "$dir/keysr") ;;
    esac
    [ "$out" = "$want" ] || fail "keys $mode: $(printf '%q' "$out")"
done
# ESC [ and ESC O with nothing behind them are Alt and that sign
for c in '[' O; do
    out=$(printf '\x1b%s' "$c" | "$fledge" run keys.fdg | sed -n 2p)
    [ "$out" = "alt+$c" ] || fail "alt+$c: $(printf '%q' "$out")"
done
out=$(printf '%s' "" | FORCE_COLOR=1 "$fledge" run keys.fdg | tail -1)
[ "$out" = "${esc}[31mplain${esc}[0m" ] || fail "FORCE_COLOR: $(printf '%q' "$out")"
out=$(printf '%s' "" | FORCE_COLOR=1 NO_COLOR=1 "$fledge" run keys.fdg | tail -1)
[ "$out" = "plain" ] || fail "NO_COLOR: $(printf '%q' "$out")"
exit $bad
