# okall.sh COMPILER: the tests of tests/ok and packages of the folder, in run, --interpret and --release
export B=$1
one() { f=$1; r=""; for m in "" --interpret --release; do a=$(timeout 300 $B test $m $f 2>/dev/null | tail -1 | cut -c1-160); case "$a" in *'"ok":true'*) ;; *FDG0031*) r=none;; *) r="BAD $f $m $a";; esac; done; echo ${r:-ok}; }
export -f one; (ls tests/ok/*.fdg; find packages -name '*.fdg') | xargs -P3 -I{} timeout 900 bash -c 'one {}' | sort | uniq -c | sort -rn | head
