#!/bin/bash
# modes.sh COMPILER FILE: the program in every mode against `run`
G=$1 F=$2 d=$(mktemp -d); trap "rm -rf $d" EXIT
$G run $F > $d/o1 2>$d/e1; echo "run: exit $?, $(wc -l < $d/o1) lines $(head -c 300 $d/e1)"
c(){ cmp -s $d/o1 $d/o2 && echo "$1 ok" || { echo "$1 DIFFERENT"; diff $d/o1 $d/o2 | head -5; }; }
$G run --interpret $F > $d/o2 2>/dev/null; c interpret
FLEDGE_TREE=1 $G run --interpret $F > $d/o2 2>/dev/null; c tree
timeout 60 $G run --hot $F > $d/o2 2>/dev/null; c hot
$G build $F -o $d/b > /dev/null; $d/b > $d/o2 2>/dev/null; c build
$G build -g $F -o $d/g > /dev/null; $d/g > $d/o2 2>/dev/null; c build-g
$G build --release $F -o $d/r --emit-c $d/r.c > $d/x || head -c 400 $d/x; $d/r > $d/o2 2>/dev/null; c release
clang -O0 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -fwrapv -w $d/r.c -o $d/a -lm -pthread -ldl; $d/a > $d/o2 2>$d/e2; c asan; grep -m2 "ERROR\|runtime error" $d/e2
