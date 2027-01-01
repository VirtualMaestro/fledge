#!/bin/bash
# msan.sh FLEDGE FILE..: the C of each program as a release under MemorySanitizer (clang, Linux): reads of memory that nothing wrote.
# Memory that an arena gets back counts as unwritten again (TN_POISON). The tests of a file run too, when this stands in a worktree
# of Fledge (tools/tests_to_main.py). J jobs. Prints `ok`, `none` (no release build), `cc`, or the report.
export B=$(realpath $1); shift
one() {
  f=$1; d=$(mktemp -d); n=$(basename $f .fdg); g=$f
  if grep -q '^test ' $f && [ -f tools/tests_to_main.py ] && python3 tools/tests_to_main.py $f $d/all.fdg >/dev/null 2>&1; then g=$(dirname $f)/zz_ms_$n.fdg; cp $d/all.fdg $g; fi
  $B build --release --emit-c $d/a.c $g -o $d/x >/dev/null 2>&1; [ $g = $f ] || rm -f $g
  [ -s $d/a.c ] || { echo "none $n"; rm -rf $d; return; }
  sed -i 's/^#define TN_POISON(p, n) ((void)0)$/void __msan_poison(void const volatile *, size_t);\n#define TN_POISON(p, n) __msan_poison((p), (size_t)(n))/' $d/a.c
  # array(n, x) looks at all bytes of x, also at those between the fields: either answer is right
  sed -i 's/^    memcpy(b, x, (size_t)size);$/&\n    __msan_unpoison(b, sizeof b);/; s/^void __msan_poison(.*$/&\nvoid __msan_unpoison(void const volatile *, size_t);/' $d/a.c
  [ -z "$PLANT" ] || sed -i "$PLANT" $d/a.c # a fault put in on purpose, to see that it is found
  if ! clang -w -g -O1 -fsanitize=memory -fno-omit-frame-pointer -fsanitize-memory-track-origins $d/a.c -o $d/a -lm -lpthread -lz 2>$d/e; then echo "cc $n $(grep -m1 'error\|undefined' $d/e | cut -c1-140)"
  else
    (cd $(dirname $f); MSAN_OPTIONS=halt_on_error=1 timeout 100 $d/a >$d/o 2>$d/r </dev/null); r=$?
    if grep -q MemorySanitizer $d/r; then echo "MSAN $n"; grep -m16 'WARNING\|#[0-7]\|created by' $d/r | cut -c1-150; else echo "ok $n $r"; fi
  fi
  rm -rf $d
}
export -f one; printf '%s\n' "$@" | xargs -P${J:-3} -I{} bash -c 'one {}'
