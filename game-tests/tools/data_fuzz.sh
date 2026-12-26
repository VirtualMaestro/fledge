#!/bin/bash
# data_fuzz.sh COMPILER SEED N: the interpreter against `run` and against release C under ASan; programs that stop with an error in the
# interpreter, or need too much memory there, are skipped. GEN=linked_fuzz for the other programs
here=$(cd $(dirname $0) && pwd); d=$(mktemp -d); trap "rm -rf $d" EXIT; cd $d
python3 $here/${GEN:-data_fuzz}.py $2 $3 > x.fdg
(ulimit -v 3000000; timeout 40 $1 run --interpret x.fdg) > i 2>ie || { echo "seed $2 skip"; exit; }
(ulimit -v 4000000; timeout 60 $1 run x.fdg) > j 2>/dev/null; rj=$?
j=ok; [ $rj = 0 ] && cmp -s i j || j="RUN exit $rj $(diff i j | sed -n 2p)"
$1 build --release x.fdg -o x --emit-c x.c > b 2>&1 || { echo "seed $2: build $(head -c 300 b)"; exit; }
clang -O0 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -fwrapv -w x.c -o a -lm -pthread -ldl || { echo "seed $2 cc"; exit; }
ASAN_OPTIONS=detect_leaks=0:hard_rss_limit_mb=2500 timeout 100 ./a > o 2>e; r=$?
[ $r = 0 ] && cmp -s i o && [ "$j" = ok ] && { echo "seed $2 ok"; exit; }
echo "seed $2: BAD $j | asan $r after $(tail -1 o) $(diff i o | sed -n 2p) $(grep -m1 -oE 'ERROR: Add[^ ]+ [^ ]+' e)"
