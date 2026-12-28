#!/usr/bin/env bash
# examples.sh FLEDGE SCENE [vg]: every program of tests/ok as a script of a C host (scene.c), in the bytecode interpreter,
# the tree interpreter and machine code, against `fledge run`; with vg under valgrind instead. Refused are programs with
# threads (FDG1027) and module-level variables (FDG0017). Works in a new folder of /dev/shm, which it names at the end.
fledge=$1 scene=$2 vg=$3 root=$(cd "$(dirname "$0")/../.." && pwd)
d=$(mktemp -d /dev/shm/examples.XXXXXX)
one() {
    n=$(basename "$1" .fdg); mkdir "$d/$n"; cd "$d/$n" || exit
    timeout 20 "$fledge" run "$1" > want 2>&1 < /dev/null
    for m in vm tree jit; do
        unset FLEDGE_TREE; [ $m = tree ] && export FLEDGE_TREE=1
        j=0; [ $m = jit ] && j=1
        if [ -n "$vg" ]; then
            # coroutines change stacks: without --max-stackframe valgrind takes that for one very large frame
            timeout 60 valgrind -q --max-stackframe=16000 --error-exitcode=99 --smc-check=all "$scene" "$1" $j > got_$m 2>&1 < /dev/null
            [ $? = 99 ] && echo "$n $m VALGRIND" || echo "$n $m clean"
            continue
        fi
        timeout 20 "$scene" "$1" $j > got_$m 2>&1 < /dev/null
        if cmp -s want got_$m; then echo "$n $m same"
        elif grep -q 'FDG1027\|FDG0017' got_$m; then echo "$n $m refused"
        else echo "$n $m DIFFERENT"; fi
    done
}
export -f one; export fledge scene vg d
ls "$root"/tests/ok/*.fdg | xargs -P3 -I{} bash -c 'one {}' > "$d/all"
awk '{ print $2, $3 }' "$d/all" | sort | uniq -c
grep 'DIFFERENT\|VALGRIND' "$d/all"
echo "$d"
