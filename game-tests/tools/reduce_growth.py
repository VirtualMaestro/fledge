# reduce_growth.py COMPILER SEED GEN OUT SECONDS [MIN]: the smallest program whose loop still grows by MIN bytes a round
import subprocess,sys,time,os,re,tempfile
C,seed,gen,out,secs=sys.argv[1:6]; MIN=int(sys.argv[6]) if len(sys.argv)>6 else 300; S=os.path.dirname(os.path.abspath(__file__)); t0=time.time(); d=tempfile.mkdtemp()
subprocess.run(['cc','-O1','-w',S+'/peak.c','-o',d+'/peak'],check=True)
src=subprocess.run(['python3',f'{S}/{gen}.py',seed,'1'],capture_output=True,text=True).stdout+open(S+'/growth_size.txt').read()
src=re.sub(r'\treturn \(s\+tall\(w\)\)%1000003\n','\tprint(str(s)+" "+str(zall(w)))\n\treturn 0\n',src); src=re.sub(r'print\("0 "\+str\(run0\(\)\)\)','run0()',src)
if os.path.exists(gen): src=open(gen).read()
def rss(n,s):
    f=f'{d}/{n}.fdg'; open(f,'w').write(re.sub(r'for i in 1\.\.(25|40) ',f'for i in 1..{n} ',s))
    if subprocess.run([C,'build','--release',f,'-o',f'{d}/x{n}'],capture_output=True).returncode: return None
    r=subprocess.run([d+'/peak',f'{d}/x{n}'],capture_output=True,text=True).stdout.split()
    return r if len(r)==2 and r[0].isdigit() else None
def grows(s):
    a=rss(2000,s)
    if not a: return False
    b=rss(6000,s)
    return bool(b) and (int(b[0])-int(a[0]))*1024/4000>MIN and abs(int(a[1])-int(b[1]))<200
def units(L):
    u=[]
    for i,l in enumerate(L):
        u.append((i,i+1))
        if l.rstrip().endswith('{'):
            n=0
            for j in range(i,len(L)):
                n+=L[j].count('{')-L[j].count('}')
                if n<=0: u.append((i,j+1)); u.append((i,j+1,'body')); break
    return sorted(u,key=lambda x:-(x[1]-x[0]))
L=[l for l in src.split('\n') if l.strip()]; print('start',grows('\n'.join(L)),len(L)); ch=True
while ch and time.time()-t0<float(secs):
    ch=False
    for u in units(L):
        if time.time()-t0>float(secs): break
        if u[1]>len(L): continue
        T=L[:u[0]]+(L[u[0]+1:u[1]-1] if len(u)>2 else [])+L[u[1]:]
        if grows('\n'.join(T)): L=T; ch=True; open(out,'w').write('\n'.join(L)); break

# then inside of lines: a call or literal becomes one of its arguments, a list item goes
def args(l):
    for m in re.finditer(r'[\(\[]',l):
        n=0; p=m.end(); cuts=[p]
        for j in range(m.start(),len(l)):
            if l[j] in '([{': n+=1
            if l[j] in ')]}':
                n-=1
                if n==0:
                    cuts.append(j+1); st=m.start()
                    while st>0 and re.match(r'[\w.]',l[st-1]): st-=1
                    A=[l[a:b-1].strip() for a,b in zip(cuts,cuts[1:])]
                    for a in A: yield l[:st]+a+l[j+1:]
                    for q in range(len(A)):
                        if len(A)>1: yield l[:p]+', '.join(A[:q]+A[q+1:])+l[j:]
                    break
            if l[j]==',' and n==1: cuts.append(j+1)
ch=True
while ch and time.time()-t0<float(secs):
    ch=False
    for i in range(len(L)):
        if L[i].startswith('fn z') or time.time()-t0>float(secs): continue
        for v in list(args(L[i])):
            if len(v)>=len(L[i]): continue
            T=L[:i]+[v]+L[i+1:]
            if grows('\n'.join(T)): L=T; ch=True; open(out,'w').write('\n'.join(L)); break
open(out,'w').write('\n'.join(L)); print(len(L),'done' if not ch else 'time')
