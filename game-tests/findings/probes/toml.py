import random,tomllib,json,subprocess,sys,math
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
def key(): return R.choice(['a','b','c-d','e_1','"x y"',"'q.r'",'"\\u00e9"','1','true','a.b','b . c','""'])
def val(d=0):
    return R.choice(['1','-0','+5','1_000','0xFf','0o17','0b101','1.5','-1e3','6.02e+23','1_0.5_0','inf','-inf','nan','true','false','"a\\tb\\u0041\\\\"',"'raw\\n'",'"""\nml\\\n   x\n"q" """',"'''\nl1\nl2'''",'1979-05-27T07:32:00Z','1979-05-27','07:32:00','""',"''",'""""q""""','01','1__0','.5','5.','_1','0x','tru','"bad\\q"','+0x1','1e','1_','"\\U0001F600"','"a\nb"'][:R.choice([28,28,28,39])]) if d>2 or R.random()<.75 else R.choice([lambda:'['+R.choice(['',' ','\n # c\n'])+', '.join(val(d+1) for _ in range(R.randrange(4)))+R.choice(['',',','\n'])+']',lambda:'{ '+', '.join(key()+' = '+val(d+1) for _ in range(R.randrange(3)))+R.choice([' ',' ',' ',', '])+'}'])()
def doc():
    o=[]
    for _ in range(R.randrange(1,6)):
        k=R.random()
        if k<.65: o.append(key()+R.choice([' = ','=','\t=\t'])+val()+R.choice(['',' # c','\t',' x' if R.random()<.1 else '']))
        elif k<.8: o.append('['+key()+']')
        elif k<.92: o.append('[['+key()+']]')
        else: o.append(R.choice(['# c','','  ','=1','a','[a','[]']))
    return R.choice(['\n','\n','\r\n']).join(o)
def norm(x):
    if isinstance(x,(bool,str)): return x
    if isinstance(x,(int,float)): return None if not math.isfinite(x) else float(x)
    if isinstance(x,list): return [norm(y) for y in x]
    if isinstance(x,dict): return {k:norm(v) for k,v in x.items()}
    return x.isoformat().replace('+00:00','Z') if hasattr(x,'isoformat') else x
D=[doc() for _ in range(N)]; f='t%s.txt'%sys.argv[1]
open(f,'w').write('\n'.join('toml %s  '%d.encode().hex() for d in D))
r=subprocess.run(['./h',f],capture_output=True,text=True); L=r.stdout.split('\n')[:-1]; print(len(D),len(L),r.returncode,r.stderr[:200]); n={}
good=0
for d,l in zip(D,L):
    try: w=norm(tomllib.loads(d.replace('\r\n','\n')))
    except tomllib.TOMLDecodeError as e: w='ERR '+str(e)
    v=bytes.fromhex(l[1:]).decode()
    g=norm(json.loads(v)) if l[0]=='+' else 'ERR '+v
    if g==w or isinstance(g,str) and isinstance(w,str): good+= not isinstance(g,str); continue
    c='takes' if isinstance(w,str) else 'refuses' if isinstance(g,str) else 'value'
    key_=(c,(w if c=='takes' else g if c=='refuses' else '')[:34]); n.setdefault(key_,[]).append((d,g,w))
print('good docs',good)
for k,x in sorted(n.items(),key=lambda t:-len(t[1])): d,g,w=min(x,key=lambda t:len(t[0])); print(len(x),k,repr(d)[:160],'GOT',str(g)[:110],'WANT',str(w)[:110])
