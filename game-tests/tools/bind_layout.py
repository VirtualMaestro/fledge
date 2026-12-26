# sizes and offsets of the structs that `fledge bind` wrote, against the headers of mingw
# bind_layout.py: run it after bind_names.py in the same folder; needs x86_64-w64-mingw32-gcc
import json,glob,subprocess,re
lay={}
for f in glob.glob('lay*.json'): lay.update(json.load(open(f)))
H='''#define _WIN32_WINNT 0x0A00
#define INITGUID
#define COBJMACROS
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <d3d12.h>
#include <d3d11.h>
#include <dxgi1_6.h>
#include <shlobj.h>
#include <mmsystem.h>
#include <iphlpapi.h>
#include <setupapi.h>
#include <wincrypt.h>
#include <mfapi.h>
#include <psapi.h>
#include <dbghelp.h>
#include <lm.h>
#include <winternl.h>
#include <commctrl.h>
#include <ras.h>
#include <winspool.h>
#include <vfw.h>
#include <pdh.h>
#include <evntrace.h>
#include <stddef.h>
'''
def cc(t):
    open('l.c','w').write(H+t); p=subprocess.run(['x86_64-w64-mingw32-gcc','-fsyntax-only','-w','-fmax-errors=0','l.c'],capture_output=True,text=True); return p.stderr
e=cc(''); print(e[:500])
have=[]; names=list(lay)
e=cc('\n'.join(f'int z{i}=sizeof({n});' for i,n in enumerate(names))); badl={int(x) for x in re.findall(r"l\.c:(\d+):",e)}; base=H.count('\n')
have=[n for i,n in enumerate(names) if base+1+i not in badl]; print(len(names),'known to mingw',len(have))
L=[]
for n in have:
    s,off=lay[n]; L.append((n,'size',s,f'_Static_assert(sizeof({n})=={s},"x");'))
    for f,o in off.items(): L.append((n,f,o,f'_Static_assert(offsetof({n},{f})=={o},"x");'))
e=cc('\n'.join(x[3] for x in L)); d={}
for m in re.finditer(r"l\.c:(\d+):\d+: error: (.*)",e): d.setdefault(int(m.group(1)),m.group(2))
w=[(L[k-base-1],v) for k,v in d.items()]
print(len(L),'checked; no such member:',sum('no member' in v for _,v in w))
for x,v in w:
    if 'no member' not in v: print(x[:3],v[:80])
