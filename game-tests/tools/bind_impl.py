# random interfaces with `fledge bind --impl`: the Fledge file must check, the C file compile
# bind_impl.py COMPILER SEED N; needs the metadata of tools/winmd.sh
import os
import subprocess,sys,re,random
F,seed,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); W=os.path.expanduser('~/.cache/fledge-winmd/windows-bindgen-0.66.0/Windows.Win32.winmd')
names=[x for x in dict.fromkeys(subprocess.run(['strings','-n','4',W],capture_output=True,text=True).stdout.split('\n')) if re.fullmatch(r'I[A-Z][A-Za-z0-9]{3,60}',x)]
r=random.Random(seed); r.shuffle(names); c={}
for x in names[:n]:
    b=f'im{seed}'
    p=subprocess.run([F,'bind',b+'.fdg','--winmd',W,'--impl',x],capture_output=True,text=True)
    k='ok'
    if p.returncode: k='skip' if ('not in the metadata' in p.stdout or 'not an interface' in p.stdout) else 'BIND '+p.stdout[:200]
    else:
        q=subprocess.run([F,'check',b+'.fdg'],capture_output=True,text=True)
        if q.returncode: k='CHECK '+q.stdout[:400]
        else:
            q=subprocess.run(['cc','-fsyntax-only','-w',b+'.c'],capture_output=True,text=True)
            if q.returncode: k='CC '+q.stderr[:300]
    if k not in('ok','skip'): print(x,k,flush=True)
    k=k.split()[0]; c[k]=c.get(k,0)+1
print(c)
