#!/bin/bash
# wasm_fuzz.sh COMPILER FIRST LAST [GEN]: random programs of data_fuzz.py (or GEN) as wasm in node against --interpret.
# Needs WASI_SDK_PATH.
here=$(cd $(dirname $0) && pwd); d=$(mktemp -d); trap "rm -rf $d" EXIT; cd $d; ok=0 skip=0 bad=0
for s in $(seq $2 $3); do
    python3 $here/${4:-data_fuzz}.py $s ${N:-14} > x.fdg
    (ulimit -v 3000000; timeout 20 $1 run --interpret x.fdg) > i 2>/dev/null || { skip=$((skip+1)); continue; }
    $1 build --target wasm32-browser x.fdg -o x.wasm > b 2>&1 || { echo "seed $s: build $(head -c 300 b)"; bad=$((bad+1)); continue; }
    timeout 60 node x.mjs > o 2> e; r=$?
    if [ $r = 0 ] && cmp -s i o; then ok=$((ok+1)); else bad=$((bad+1)); echo "seed $s BAD exit $r $(diff i o | sed -n 2p | cut -c1-120) $(tail -c 200 e)"; fi
done
echo "$2..$3 ${4:-data_fuzz}: ok $ok bad $bad skipped $skip"
