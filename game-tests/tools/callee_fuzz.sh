#!/bin/bash
# callee_fuzz.sh COMPILER SEED N : the interpreter against release C under ASan; GEN=callee_fuzz_mild or loop_fuzz for the other programs
d=$(mktemp -d); trap 'rm -rf $d' EXIT; F=$1
python3 $(dirname $0)/${GEN:-callee_fuzz}.py $2 $3 > $d/x.fdg; timeout 100 $F run --interpret $d/x.fdg > $d/i 2>$d/ie || { echo "seed $2: interp $(head -c 600 $d/i $d/ie)"; exit; }
$F build --release $d/x.fdg -o $d/x --emit-c $d/x.c > $d/b 2>&1 || { echo "seed $2: build $(head -c 300 $d/b)"; exit; }
clang -O0 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -fwrapv -w $d/x.c -o $d/a -lm -pthread -ldl || { echo "seed $2 cc"; exit; }
ASAN_OPTIONS=detect_leaks=0 timeout 100 $d/a > $d/o 2>$d/e; [ $? = 0 ] && cmp -s $d/i $d/o && { echo "seed $2 ok"; exit; }
echo "seed $2: BAD after $(tail -1 $d/o) $(diff $d/i $d/o | sed -n 2p) $(grep -m1 -oE 'ERROR: Add[^ ]+ [^ ]+' $d/e)"
