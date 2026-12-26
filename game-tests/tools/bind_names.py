# random names of the metadata: does what `fledge bind` writes check and compile; sizes and offsets against mingw
# bind_names.py COMPILER SEED ROUNDS NAMES_IN_A_ROUND; needs the metadata of tools/winmd.sh, writes laySEED.json
import subprocess,random,re,sys,os
F,seed,n,per=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); W=os.path.expanduser('~/.cache/fledge-winmd/windows-bindgen-0.66.0/Windows.Win32.winmd')
names=[x for x in dict.fromkeys(subprocess.run(['strings','-n','4',W],capture_output=True,text=True).stdout.split('\n')) if re.fullmatch(r'[A-Z][A-Za-z0-9_]{3,60}',x)]
bad=set(open('bad.txt').read().split()) if os.path.exists('bad.txt') else set(); names=[x for x in names if x not in bad]; r=random.Random(seed); cnt={}; lay={}
def add(k,m=''): 
    cnt[k]=cnt.get(k,0)+1
    if m and cnt[k]<=8: print(k,m,flush=True)
for k in range(n):
    pick=r.sample(names,per*3); b=f'b{seed}'
    while True:
        p=subprocess.run([F,'bind',b+'.fdg','--winmd',W,*(['--impl'] if 0 else []),*pick[:per]],capture_output=True,text=True,errors='replace')
        if p.returncode==0: break
        m=re.search(r'`(\w+)` is not in the metadata',p.stdout)
        if m and m.group(1) in pick: pick.remove(m.group(1)); open('bad.txt','a').write(m.group(1)+'\n')
        else: add('BIND',' '.join(pick[:per])+' '+(p.stdout+p.stderr)[:300]); pick=[]; 
        if len(pick)<per: break
    if len(pick)<per: continue
    use=pick[:per]
    p=subprocess.run([F,'check',b+'.fdg'],capture_output=True,text=True)
    if p.returncode or '"ok":true' not in p.stdout: add('CHECK',' '.join(use)+' '+p.stdout[:500]); continue
    p=subprocess.run(['cc','-fsyntax-only','-w',b+'.c'],capture_output=True,text=True)
    if p.returncode: add('CC',' '.join(use)+' '+p.stderr[:500]); continue
    t=open(b+'.fdg').read()
    for m in re.finditer(r'// (\d+) bytes\nstruct (\w+) \{',t):
        w=re.search(r'\nfn write_'+m.group(2)+r'\(p: ptr.*?\n\}',t,re.S)
        off={}
        for f in re.finditer(r'(?:com\.put_\w+\(p, |com\.offset\(p, )(\d+)\)?(?:, | ?\)?,? ?)v\.(\w+)\)',w.group() if w else ''): off[f.group(2)]=int(f.group(1))
        lay[m.group(2)]=(int(m.group(1)),off)
    add('ok')
print(cnt,'structs',len(lay))
import json; json.dump(lay,open(f'lay{seed}.json','w'))
