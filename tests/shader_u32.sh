#!/bin/bash
# A value that does not fit in a u32 item or field stops a program that uses vector types too (FDG1017); it used to
# be stored wrapped at 32 bits, as GPU code does.
# Usage: tests/shader_u32.sh [path to fledge]
fledge=$(realpath "${1:-$(dirname "$0")/../target/release/fledge}")
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cd "$dir" || exit 1
bad=0
n=0
for line in 'b[0] += (-166)' 'b[0] -= 6' 'b[1] *= 5000000000' 's.n += (-166)' 's.n -= 6' 'b[0] = b[0]-6'; do
    n=$((n + 1))
    printf 'struct U {\n\tn: u32\n}\nfn main() {\n\tlet v = vec2(1.0)\n\tlet b: [u32] = [5, 1]\n\tlet s = U { n: 5 }\n\t%s\n\tprint(b[0]+s.n)\n\tprint(v.x)\n}\n' "$line" > p$n.fdg
    "$fledge" build p$n.fdg -o fast > log && "$fledge" build --release p$n.fdg -o release > log || { echo "FAIL build $line: $(cat log)"; bad=1; continue; }
    for cmd in "$fledge run p$n.fdg" "$fledge run --interpret p$n.fdg" ./fast ./release; do
        out=$($cmd 2>&1)
        [[ $? = 101 && $out == *'"code":"FDG1017"'* ]] || { echo "FAIL [$cmd] $line: $out"; bad=1; }
    done
done
# In code of a shader it wraps and int(x) keeps the bits, also in an operator of a struct, which no call names.
cat > op.fdg <<'F'
value struct Wide {
	low: u32
	high: u32
}
fn -(a, b: Wide) -> Wide { return Wide { low: a.low-b.low, high: a.high-b.high-select(u32(0), u32(1), a.low<b.low) } }
fn _negative(a: Wide) -> bool { return int(a.high)<0 }
fn <(a, b: Wide) -> bool { return _negative(a-b) }
@compute(1)
fn go(@builtin(global_invocation_id) id: uvec3, xs: [u32]) {
	let d = Wide { low: xs[0], high: xs[1] }-Wide { low: xs[2], high: xs[3] }
	xs[0] = d.low
	xs[1] = d.high
	let none = Wide { low: 0, high: 0 }
	if d>none { xs[2] = u32(7) }
	xs[3] = ~d.low
	if ~d.high==0 { xs[3] = xs[3]+1 }
}
fn main() {
	let xs: [u32] = [3, 1, 5, 1]
	go(uvec3(0, 0, 0), xs)
	print($"{xs[0]} {xs[1]} {xs[2]} {xs[3]}")
}
F
"$fledge" build op.fdg -o fast > log && "$fledge" build --release op.fdg -o release > log || { echo "FAIL build op.fdg: $(cat log)"; bad=1; }
for cmd in "$fledge run op.fdg" "$fledge run --interpret op.fdg" ./fast ./release; do
    out=$($cmd 2>&1)
    [[ $out == "4294967294 4294967295 5 2" ]] || { echo "FAIL [$cmd] op.fdg: $out"; bad=1; }
done
exit $bad
