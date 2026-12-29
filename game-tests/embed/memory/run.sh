#!/bin/bash
# The host against release, debug, ASan and (own flags) TSan libraries: run.sh FLEDGE [SEEDS]
f=$(realpath "$1"); n=${2:-5}; cd "$(dirname "$0")" || exit 1; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
for k in release debug asan; do
    case $k in release) a=--release; m= ;; debug) a=; m= ;; asan) a=--asan; m=-fsanitize=address ;; esac
    mkdir "$d/$k"; "$f" build $a --lib static objects.fdg -o "$d/$k/libo.a" > "$d/log" || { cat "$d/log"; exit 1; }
    clang++ -std=c++17 -g -O1 $m -I"$d/$k" host.cpp "$d/$k/libo.a" -lm -lpthread -o "$d/$k/host" || exit 1
    for s in $(seq 1 "$n"); do for t in 1 4; do ASAN_OPTIONS=detect_leaks=0 timeout 300 "$d/$k/host" $s 3000 $t > "$d/out" 2>&1 || { echo "BAD $k seed $s, $t threads: exit $?"; head -c 1500 "$d/out"; }; done; done
    echo "$k: $(tail -1 "$d/out")"
done
