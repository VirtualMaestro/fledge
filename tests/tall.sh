#!/bin/bash
# Long expressions and deeply nested code: up to the limits of the parser (`tall`, `deeper`) every way to build a program
# takes them, and above them the answer is FDG0002, not a crash of the compiler.
# Usage: tests/tall.sh [path to fledge]
fledge=$(realpath "${1:-$(dirname "$0")/../target/release/fledge}")
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cd "$dir" || exit 1
bad=0
fail() { echo "FAIL $*"; bad=1; }
rep() { perl -e 'print $ARGV[0] x $ARGV[1]' -- "$1" "$2"; }
line() { tr -d '\r' | tr '\n' ' '; }

# same NAME WANT [run]: x.fdg prints WANT in all modes, or only without a C compiler
same() {
    local got m
    got=$("$fledge" run x.fdg 2>&1 | line); [ "$got" = "$2" ] || fail "$1, run: ${got:0:300}"
    got=$("$fledge" run --interpret x.fdg 2>&1 | line); [ "$got" = "$2" ] || fail "$1, run --interpret: ${got:0:300}"
    [ "$3" = run ] && return
    command -v clang > /dev/null || command -v gcc > /dev/null || { echo "SKIP $1, build --release: no C compiler"; return; }
    for m in --release -g; do
        "$fledge" build $m x.fdg -o x.x > log 2>&1 || { fail "$1, build $m: $(head -c 300 log)"; continue; }
        got=$(./x.x 2>&1 | line); [ "$got" = "$2" ] || fail "$1, build $m: ${got:0:300}"
    done
}
# refused NAME EXPRESSION: too long, and nothing worse
refused() {
    printf 'struct L { l: L, k: int }\n\nfn go(x: int, t: str, o: int?, s: L) {\n\tprint(%s)\n}\n\nfn main() {}\n' "$2" > x.fdg
    local got; got=$("$fledge" check x.fdg 2>&1)
    [[ $got == *'"code":"FDG0002","message":"this expression is too long; split it with a variable"'* ]] || fail "$1: ${got:0:300}"
}

cat > x.fdg <<END
fn main() {
	let x = len(args())+1
	let t = "a"
	let o: int? = none
	print($(rep x+ 2900)x)
	print(len($(rep t+ 2900)t))
	print($(rep 'x==1&&' 2900)true)
	print($(rep 'o??' 900)7)
	print(len(\$"$(rep '{x}b' 100)"))
}
END
same "long expressions" "2901 2901 true 7 200 "

# (clang takes long for so many numbers in one text)
cat > x.fdg <<END
fn main() {
	let x = len(args())+1
	print(len(\$"$(rep '{x}b' 1400)"))
}
END
same "text with values" "2800 " run

# `build -g` took twice as long for every level of `if let`
cat > x.fdg <<END
fn nested(o: int?) -> int {
	var k = 0
	$(rep 'for i in 0..1 { ' 150)k += 1$(rep ' }' 150)
	$(rep 'if let v = o { ' 150)k += v$(rep ' }' 150)
	k += $(rep 'k==0 ? 1 : ' 150)2
	k += $(rep '(o??' 150)5$(rep ')' 150)
	return k
}

fn main() { print(nested(3)) }
END
same "nested code" "9 "

refused "sum" "$(rep x+ 20000)x"
refused "sum of texts" "$(rep t+ 3100)t"
refused "&&" "$(rep 'x==1&&' 3100)true"
refused "??" "$(rep 'o??' 20000)7"
refused "fields" "s$(rep .l 1500).k"
refused "text with values" "len(\$\"$(rep '{x}b' 8000)\")"

[ $bad = 0 ] && echo "tall: passed"
exit $bad
