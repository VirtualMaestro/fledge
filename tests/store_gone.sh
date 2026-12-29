#!/bin/bash
# `xs[i].a = f()` and `m[k].a = f()` on a value struct or vector, where f removes the item or the key: the same error in
# every mode as for `xs[i] = f()` and `m[k] += f()`, and nothing is written outside of the array or map.
# Usage: tests/store_gone.sh [path to fledge]
fledge=$(realpath "${1:-$(dirname "$0")/../target/release/fledge}")
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cd "$dir" || exit 1
bad=0
cat > w.fdg <<'EOF'
value struct V {
	a: int
	b: int
}

struct W {
	vs: [V]
	m: {str: V}
	ps: [vec3]
	n: {int: vec3}
}

fn gone(w: W) -> int {
	while len(w.vs)>0 { pop(w.vs) }
	while len(w.ps)>0 { pop(w.ps) }
	remove(w.m, "a")
	remove(w.n, 1)
	return 1
}

fn main() {
	let w = W { vs: [V { a: 1, b: 2 }], m: {"a": V { a: 1, b: 2 }}, ps: [vec3(1.0)], n: {1: vec3(1.0)} }
	match args()[0] {
		"1" => { w.vs[0].a = gone(w) }
		"2" => { w.vs[0].a += gone(w) }
		"3" => { w.ps[0].x = f32(gone(w)) }
		"4" => { w.ps[0].zy = vec2(f32(gone(w))) }
		"5" => { w.m["a"].a = gone(w) }
		"6" => { w.m["a"].b -= gone(w) }
		"7" => { w.n[1].x = f32(gone(w)) }
		_ => { print("no such case") }
	}
	print("still running")
}
EOF
"$fledge" build w.fdg -o w > out || { cat out; exit 1; }
modes="run interpret tree build"
if command -v clang >/dev/null || command -v gcc >/dev/null || command -v cc >/dev/null; then
    "$fledge" build --release w.fdg -o r > out || { cat out; exit 1; }
    modes="$modes release"
fi
for k in 1 2 3 4 5 6 7; do
    case $k in
        [1-4]) want=FDG1001 ;;
        *) want=FDG1011 ;;
    esac
    for mode in $modes; do
        case $mode in
            run) out=$("$fledge" run w.fdg $k 2>&1) ;;
            interpret) out=$("$fledge" run --interpret w.fdg $k 2>&1) ;;
            tree) out=$(FLEDGE_TREE=1 "$fledge" run --interpret w.fdg $k 2>&1) ;;
            build) out=$(./w $k 2>&1) ;;
            release) out=$(./r $k 2>&1) ;;
        esac
        case $out in
            *"$want"*) ;;
            *) echo "FAIL case $k, $mode: want $want, got: $out"; bad=1 ;;
        esac
    done
done
[ $bad = 0 ] && echo "stores into what is gone: ok"
exit $bad
