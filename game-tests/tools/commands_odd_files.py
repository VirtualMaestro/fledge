#!/usr/bin/env python3
"""commands_odd_files.py COMPILER: every command with empty, cut, binary, huge, cyclic and missing files, folders and odd places; prints panics,
internal errors, signals and what takes 40 s. Works in ./w and ./t below the current folder."""
import subprocess,os,sys,itertools,shutil
F=sys.argv[1]; W=os.path.abspath('w'); os.makedirs(W,exist_ok=True); os.chdir(W)
good='use fs\n\nstruct P { a: int, b: str }\n\n// doc\nfn add(a, b: int) -> int { return a+b }\n\nfn main() {\n\tlet p = P { a: 1, b: "x" }\n\tprint(add(p.a, 2), p.b)\n}\n\ntest "t" { assert add(1, 2)==3 }\n'
files={'good.fdg':good.encode(),'empty.fdg':b'','bom.fdg':b'\xef\xbb\xbf'+good.encode(),'crlf.fdg':good.replace('\n','\r\n').encode(),'cr.fdg':good.replace('\n','\r').encode(),'bad8.fdg':b'fn main() { print("\xff\xfe") }\n','zero.fdg':b'fn main() {\x00 print(1) }\n','nonl.fdg':good.encode()[:-1],'cut.fdg':good.encode()[:90],'cut2.fdg':good.encode()[:131],'long.fdg':b'fn main() { print("'+b'a'*300000+b'") }\n','deep.fdg':b'fn main() { print('+b'('*20000+b'1'+b')'*20000+b') }\n','sp ace \xc3\xa9.fdg'.encode('latin1').decode('utf8'):good.encode(),'uni.fdg':'fn main() { let \u00e9 = "\U0001F600"; print(\u00e9) }\n'.encode(),'comment.fdg':b'/* never closed','string.fdg':b'fn main() { print("never closed','fmt.fdg':b'fn main() { print($"{") }\n','attr.fdg':b'@','at2.fdg':b'@export @wide @','noext':good.encode(),'json.fdg':b'{"a": 1}','only.fdg':b'test "a" { }','usebad.fdg':b'use nothing.here\nuse "../x"\nuse good as\nfn main() {}\n','self.fdg':b'use self\nfn main() {}\n','cyc1.fdg':b'use cyc2\nfn main() { print(cyc2.b()) }\nfn a() -> int { return 1 }\n','cyc2.fdg':b'use cyc1\nfn b() -> int { return cyc1.a() }\n','nums.fdg':b'fn main() { print(1e999999, 0x, 0b2, 1__2, 99999999999999999999999999999999999999999, 1.5.5, 0xffffffffffffffffffffffffffffffffffffffff) }\n'}
for n,b in files.items(): open(n,'wb').write(b)
os.makedirs('dir.fdg',exist_ok=True); 
try: os.symlink('loop.fdg','loop.fdg')
except OSError: pass
names=list(files)+['dir.fdg','loop.fdg','missing.fdg','','/','.','-','/dev/null']
cmds=['check','fix','fmt','fmt --check','lint','run','run --interpret','test','test --list','test --coverage','build -o out','build --release -o out','build --release --emit-c o.c -o out','build --lib static -o out.a','build --target wasm32-browser -o out.wasm','context @ main','context @','query symbols','query uses @ add','query calls @','query','api','impact @ add','impact','verify','rename @ add plus --dry','rename @ add','rename','doc','bind','shader','shader @ --target glsl','explain','spec','eval','snapshot','migrate','profile','doctor','completion bash','prove','bench','watch --once','add x','remove x','install','lock','init','init @','cap','permissions','query types @ 3:4','query at @ 6:5','query at @ 999:999','query at @ 0:0','query at @ -1:x']
import re
hits={}
env={k:v for k,v in os.environ.items() if not k.endswith('_BASE_URL')}
from concurrent.futures import ThreadPoolExecutor
def one(t):
    c,n=t; a=c.split(' '); a=[n if x=='@' else x for x in a] if '@' in a else a[:1]+[n]+a[1:] if a[0] not in('build','run') else a+[n]
    d=f'{W}/../t/{abs(hash(t))}'; shutil.copytree(W,d,symlinks=True)
    try: p=subprocess.run([F]+a,cwd=d,capture_output=True,timeout=40,env=env,stdin=subprocess.DEVNULL); o=(p.stdout+p.stderr).decode('utf8','replace'); s=p.returncode
    except subprocess.TimeoutExpired: o='';s='slow'
    except ValueError: o='';s=0
    shutil.rmtree(d,ignore_errors=True)
    bad=None
    if 'panicked' in o or 'internal' in o.lower() and 'internal/' not in o: bad=re.search(r'(panicked at[^\n]*\n[^\n]*|[^\n]*[Ii]nternal[^\n]*)',o)[0][:260]
    elif 'FDG1033' in o: bad='FDG1033'
    elif s=='slow' or (isinstance(s,int) and s<0): bad=f'exit {s}'
    return a,n,bad
shutil.rmtree('../t',ignore_errors=True)
with ThreadPoolExecutor(4) as x:
    for a,n,bad in x.map(one,itertools.product(cmds,names)):
        if bad: 
            k=(bad[:120]); hits.setdefault(k,[]).append(' '.join(a))
for k,v in hits.items(): print(len(v),repr(k),v[:4])
print('done')
