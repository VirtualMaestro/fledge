# kept.sh FLEDGE FILE ARGS: memory of the main arena that stays after each function, by caller
S=/tmp/claude-0/s/906597951745/scratchpad; F=$1; P=$2; shift 2
$F build --release --emit-c kp.c $P -o kp0 >/dev/null; cat kp.c $S/at/keep/hook.c > kq.c
clang -O1 -no-pie -w -finstrument-functions kq.c -o kq -lm -lpthread -ldl || exit 1
./kq "$@" >/dev/null; python3 - <<'P'
import subprocess,bisect,collections
n=sorted((int(l.split()[0],16),l.split()[2]) for l in subprocess.run(['nm','kq'],capture_output=True,text=True).stdout.splitlines() if len(l.split())==3 and l.split()[1] in 'tT')
A=dict(n); R=[l.split() for l in open('kept.txt')]
N=lambda h:A.get(int(h,16),h); T=collections.defaultdict(lambda:[0,0,0])
for f,p,c,e,i in R: t=T[N(f)]; t[0]+=int(c); t[1]+=int(e); t[2]+=int(i)
print('exclusive'); [print(f'{v[1]>>10:9} KB {v[0]:9} calls  {k}') for k,v in sorted(T.items(),key=lambda x:-abs(x[1][1]))[:22]]
print('inclusive by caller'); [print(f'{int(i)>>10:9} KB {c:>9} calls  {N(f)} from {N(p)}') for f,p,c,e,i in sorted(R,key=lambda r:-int(r[4]))[:45]]
P
