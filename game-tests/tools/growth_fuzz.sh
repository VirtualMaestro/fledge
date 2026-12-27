#!/bin/bash
# growth_fuzz.sh COMPILER SEED: bytes a round of one loop (3000 and 12000 rounds, release) while the live data stays as large
S=$(cd $(dirname $0) && pwd); d=$(mktemp -d); trap 'rm -rf $d' EXIT; cd $d; ulimit -v 6000000
python3 $S/${GEN:-setter_fuzz}.py $2 1 > a.fdg; C=$1
sed -i -E 's/^	return \(s\+tall\(w\)\)%1000003$/	print(str(s)+" "+str(zall(w)))\n	return 0/; s/^	print\("0 "\+str\(run0\(\)\)\)/	run0()/' a.fdg; cat $S/growth_size.txt >> a.fdg
cc -O1 -w $S/peak.c -o peak; m(){ sed -E "s/for i in 1\.\.(25|40) /for i in 1..$1 /" a.fdg > b.fdg; $C build --release b.fdg -o b >e 2>&1 || { echo "build $(grep -oE '"message":"[^"]*","at":"[^"]*"' e| head -1)"; return; }; $d/peak ./b; }
a=($(m 3000)); b=($(m 12000)); case ${a[0]}${b[0]} in *[!0-9]*) echo "seed $2 err ${a[*]} ${b[*]}" | cut -c1-200; exit;; esac
echo "seed $2 $(( (b[0]-a[0])*1024/9000 )) live ${a[1]} ${b[1]}"
