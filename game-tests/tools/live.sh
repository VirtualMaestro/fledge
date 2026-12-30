# live.sh FLEDGE FILE ARGS: large blocks (malloc) that are still there at the end, by the functions that asked for them
D=$(cd "$(dirname "$0")" && pwd); [ -f mtrack.so ] || clang -O1 -shared -fPIC "$D/mtrack.c" -o mtrack.so -ldl
F=$1; P=$2; shift 2
$F build --release --emit-c lv.c $P -o lv0 > /dev/null; clang -O1 -no-pie -w -fno-omit-frame-pointer -mno-omit-leaf-frame-pointer lv.c -o lv -lm -lpthread -ldl
LD_PRELOAD=./mtrack.so ./lv "$@" > /dev/null
python3 - <<'P'
import subprocess,bisect,collections
n=sorted((int(l.split()[0],16),l.split()[2]) for l in subprocess.run(['nm','lv'],capture_output=True,text=True).stdout.splitlines() if len(l.split())==3 and l.split()[1] in 'tT')
A=[x[0] for x in n]
def N(h):
    a=int(h,16); i=bisect.bisect(A,a)-1
    return n[i][1].removeprefix('f_') if a and i>=0 and a<A[-1]+100000 else '-'
T=collections.defaultdict(lambda:[0,0])
for l in open('live.txt'):
    z,*b=l.split(); k=' < '.join(x for x in (N(h) for h in b) if x!='-'); T[k][0]+=int(z); T[k][1]+=1
print(sum(v[0] for v in T.values())>>10,'KB live')
for k,v in sorted(T.items(),key=lambda x:-x[1][0])[:14]: print(f'{v[0]>>10:8} KB {v[1]:7} blocks  {k}')
P
