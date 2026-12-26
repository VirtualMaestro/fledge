# red.py COMPILER FILE REGEX CMD...: makes FILE smaller while the output of `COMPILER CMD.. FILE` fits REGEX
import re,subprocess,sys,os
F,p,rx,*cmd=sys.argv[1:]; q=p.replace('.fdg','.r.fdg'); src=open(p).read(); at=src.find('fn main()'); tail=src[at:] if at>0 and 'KEEP' in os.environ else ''; src=src[:len(src)-len(tail)]
def ok(s):
    open(q,'w').write(s+tail)
    try: r=subprocess.run([F,*cmd[:1],q,*cmd[1:]],capture_output=True,text=True,errors='replace',timeout=20)
    except subprocess.TimeoutExpired: return False
    return re.search(rx,r.stdout+r.stderr) is not None
assert ok(src)
def lines(s):
    L=s.split('\n'); k=len(L)//2
    while k>=1:
        i=0
        while i<len(L):
            t=L[:i]+L[i+k:]
            if ok('\n'.join(t)): L=t
            else:
                # a block: the head and its closing brace
                if k==1 and L[i].endswith('{'):
                    ind=re.match(r'\t*',L[i]).group(); j=next((j for j in range(i+1,len(L)) if L[j].startswith(ind+'}')),None)
                    if j and ok('\n'.join(L[:i]+L[i+1:j]+L[j+1:])): L=L[:i]+L[i+1:j]+L[j+1:]; continue
                    if j and ok('\n'.join(L[:i]+L[j+1:])): L=L[:i]+L[j+1:]; continue
                i+=k
        k//=2
    return '\n'.join(L)
def spans(s):
    st=[]; o=[]
    for i,c in enumerate(s):
        if c in '([': st.append(i)
        elif c in ')]' and st:
            a=st.pop(); o.append((a,i+1)); w=re.search(r'[\w.]+$',s[:a]); 
            if w: o.append((w.start(),i+1))
    return sorted(o,key=lambda x:x[0]-x[1])
def exprs(s):
    done=False
    while not done:
        done=True
        for a,b in spans(s):
            x=s[a:b]; inner=x[1:-1] if x[0] in '([' else x[x.index(next(c for c in x if c in '([')) +1:-1]
            parts=[]; d=0; c=0
            for i,ch in enumerate(inner):
                if ch in '([': d+=1
                elif ch in ')]': d-=1
                elif d==0 and ch in ',+-*/%&|^<>=!' : parts.append(inner[c:i].strip()); c=i+1
            parts.append(inner[c:].strip())
            for y in ['1','1.0','true','i','p0']+[z for z in parts if z and z!=x]:
                if len(y)<len(x) and ok(s[:a]+y+s[b:]): s=s[:a]+y+s[b:]; done=False; break
            if not done: break
    return s
for _ in range(3):
    o=src; src=lines(src); src=exprs(src)
    if o==src: break
ok(src); print(src)
