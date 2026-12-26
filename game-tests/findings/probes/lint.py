import subprocess,sys,json,os
F=sys.argv[1]
cases=[l for l in open(sys.argv[2]).read().split('### ')[1:]]
for c in cases:
    h,b=c.split('\n',1); name,want=h.rsplit('|',1); want=want.split()
    open('l.fdg','w').write(b)
    r=subprocess.run([F,'lint','l.fdg'],capture_output=True,text=True)
    try: j=json.loads(r.stdout or r.stderr)
    except Exception: print('??',name,r.stdout[:200],r.stderr[:200]); continue
    got=[(w['code'],w.get('line',w.get('at')),w['message'][:90]) for w in j.get('warnings',[])+j.get('errors',[])]
    codes=[g[0][3:] for g in got]
    ok=sorted(codes)==sorted(want)
    ex=''
    if ok and want:
        a=subprocess.run([F,'run','l.fdg'],capture_output=True,text=True,stdin=subprocess.DEVNULL,timeout=20) if '2108' not in want else None
        subprocess.run([F,'lint','--fix','l.fdg'],capture_output=True)
        if a:
            z=subprocess.run([F,'run','l.fdg'],capture_output=True,text=True,timeout=20)
            f=lambda r:(r.returncode,r.stdout)
            if f(a)!=f(z): ex='FIX CHANGES '+repr(f(a))+repr(f(z))
    if not ok or ex: print('BAD' if not ok else 'FIX',name,'| want',want,'| got',got,ex)
print(len(cases),'cases')
