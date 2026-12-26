import random,json,csv,io,subprocess,sys,urllib.parse as U,base64,binascii,datetime,tomllib,unicodedata as ud,re,hashlib,hmac,gzip,zlib,struct,math
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2]) if len(sys.argv)>2 else 400
C=[]  # op,a,b,c, check(kind,result)->None or text
b=lambda s:s if isinstance(s,bytes) else s.encode('utf8','surrogatepass')
def add(op,a,B='',c='',chk=None): C.append((op,b(a),b(B),b(c),chk))
def eq(exp):
    exp=None if exp is None else b(exp)
    return lambda ok,r:None if (not ok if exp is None else ok and r==exp) else 'want %r'%(exp,)
ch='ab cdeé日😀"\\/\n\t,;=&%+#\'<>0129.-_~[]{}|'
def fa(p,s):
    p=re.compile(p,re.A); o=[]; at=0; prev=-1
    while at<=len(s):
        m=p.search(s,at)
        if not m: break
        if m.end()==m.start():
            if m.start()!=prev: o.append(m)
            at=m.end()+1
        else: o.append(m); at=m.end()
        prev=m.end()
    return o
def rs(n=12,al=ch): return ''.join(R.choice(al) for _ in range(R.randrange(n)))
def jv(d=0):
    k=R.randrange(9 if d<4 else 6)
    if k==0: return None
    if k==1: return R.random()<.5
    if k==2: return R.randrange(-10**6,10**6)
    if k==3: return R.choice([R.uniform(-1e3,1e3),struct.unpack('d',R.randbytes(8))[0],0.1,1e21,1e-7,2**53,1e22,123456789012345678.])
    if k in(4,5): return rs()
    if k in(6,7): return [jv(d+1) for _ in range(R.randrange(4))]
    return {rs(5):jv(d+1) for _ in range(R.randrange(4))}
def norm(x):
    if isinstance(x,bool) or x is None or isinstance(x,str): return x
    if isinstance(x,(int,float)): return None if math.isnan(x) or math.isinf(x) else float(x)
    if isinstance(x,list): return [norm(y) for y in x]
    return {k:norm(v) for k,v in x.items()}
def strict(s):
    def bad(c): raise ValueError(c)
    return json.loads(s,parse_constant=bad)
def jc(txt):
    try: w=norm(strict(txt)); 
    except (ValueError,RecursionError): w='ERR'
    def f(ok,r):
        if w=='ERR': return None if not ok else 'python refuses'
        if not ok: return 'python takes'
        g=norm(strict(r.decode('utf8','surrogatepass')))
        return None if g==w and str(g)==str(w).replace('-0.0','0.0') or g==w else 'want %r'%(w,)
    return f
for _ in range(N):
    v=jv()
    try: t=json.dumps(v,ensure_ascii=R.random()<.5,allow_nan=False,indent=R.choice([None,1]))
    except ValueError: continue
    add('json',t,chk=jc(t)); add('pretty',t,chk=jc(t))
    if t:
        i=R.randrange(len(t)); m=R.choice([t[:i],t[:i]+t[i+1:],t[:i]+R.choice('{}[],:"0-+.eE\\ tnu1')+t[i:]])
        add('json',m,chk=jc(m))
    # csv
    rows=[[rs(6,'ab,"\n\r x') for _ in range(R.randrange(1,4))] for _ in range(R.randrange(1,4))]
    rows=[r for r in rows if r!=['']]
    s=io.StringIO(); csv.writer(s,lineterminator=R.choice(['\n','\r\n'])).writerows(rows)
    add('csv',s.getvalue(),chk=lambda ok,r,w=rows:None if ok and json.loads(r)==w else 'want %r'%w)
    add('csvw',json.dumps(rows),chk=lambda ok,r,w=rows:None if ok and list(csv.reader(io.StringIO(r.decode(),newline='')))==w else 'want %r'%w)
    a=rs(); add('enc',a,chk=eq(U.quote(a,safe='')))
    q=[(rs(5),rs(5)) for _ in range(3)]; q=[x for x in q if x[0]]
    e=U.urlencode(q); add('q',e,chk=lambda ok,r,w=dict(q):None if ok and json.loads(r)==w else 'want %r'%w)
    a=rs(8,'%aA4fé0+zG '); 
    gd=not re.search('%(?![0-9a-fA-F]{2})',a); add('dec',a,chk=(lambda ok,r,w=U.unquote_to_bytes(a):None if ok and r==w else 'want %r'%w) if gd else eq(None))
    base=R.choice(['http://a/b/c/d;p?q','http://a','http://a/','http://a/b/../c','https://h.x:80/x/y/?z#f'])
    seg=['..','.','x','','y;z','g','?q','#f','/','//h','a:b']
    ref=R.choice(['','/','//h/','?','#'])+'/'.join(R.choice(seg) for _ in range(R.randrange(5)))
    
    d=R.randbytes(R.randrange(20)); add('b64',d,chk=eq(base64.b64encode(d))); add('b64u',d,chk=eq(base64.urlsafe_b64encode(d).rstrip(b'=')))
    add('ub64',base64.b64encode(d),chk=eq(d)); add('ub64',base64.b64encode(d).rstrip(b'='),chk=eq(d))
    d=R.choice([rs().encode(),R.randbytes(3),R.choice([b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xc0\x80',b'\xe0\x80\x80',b'\xf4\x8f\xbf\xbf',b'\xef\xbf\xbf'])])
    try: d.decode(); k='true'
    except UnicodeDecodeError: k='false'
    add('utf',d,chk=eq(k))
    t=R.randrange(-62135596800000,253402300799999); dt=datetime.datetime(1970,1,1)+datetime.timedelta(milliseconds=t)
    f=''.join(R.choice(['%Y','%m','%d','%H','%M','%S','%j','%a','%b','%%','%f','-','T',' ']) for _ in range(5))
    add('fmt',str(t),f,chk=eq(dt.strftime(f.replace('%Y','%04d'%dt.year if '%Y' in f else ''))) if True else None)
    full='%Y-%m-%dT%H:%M:%S.%f'; tx='%04d'%dt.year+dt.strftime('-%m-%dT%H:%M:%S.%f'); add('tparse',tx,full,chk=eq(str(t)))
    y,mo,dd=R.randrange(1,10000),R.randrange(0,14),R.randrange(0,33)
    try: w=str(int((datetime.datetime(y,mo,dd)-datetime.datetime(1970,1,1)).total_seconds()*1000))
    except ValueError: w=None
    add('tparse','%04d-%02d-%02d'%(y,mo,dd),'%Y-%m-%d',chk=eq(w))
    cps=''.join(chr(c) for c in (R.choice([R.randrange(0x20,0x3000),R.randrange(0xAC00,0xD7A3),R.randrange(0x300,0x370),R.randrange(0xF900,0xFB50),R.randrange(0x1D100,0x1D200),R.randrange(0x1100,0x1200)]) for _ in range(6)) if ud.category(chr(c)) not in('Cn','Cs'))
    add('nfc',cps,chk=eq(ud.normalize('NFC',cps))); add('up',cps,chk=('case',cps.upper())); add('low',cps,chk=('case',cps.lower()))
    d=R.randbytes(R.randrange(300)); k=R.randbytes(R.randrange(200))
    if N<=2000: add('sha',d,k,chk=eq(hashlib.sha256(d).hexdigest()+hashlib.sha512(d).hexdigest()+hashlib.blake2b(d,digest_size=32).hexdigest()+hmac.new(k,d,'sha256').hexdigest()+hmac.new(k,d,'sha512').hexdigest()))
    d=bytes(R.choice(b'abc') for _ in range(R.randrange(3000))); z=(gzip.compress if R.random()<.5 else zlib.compress)(d,R.randrange(1,10)); add('inf',z,chk=eq(d))
    z2=bytearray(z); z2[R.randrange(len(z2))]^=1<<R.randrange(8); z2=bytes(z2)
    try:
        o=zlib.decompressobj(47); w=o.decompress(z2)+o.flush(); w=w if o.eof and not o.unused_data else None
    except zlib.error: w=None
    add('inf',z2,chk=eq(w))
    x=R.choice([struct.unpack('d',R.randbytes(8))[0],R.uniform(-1e5,1e5),float(R.randrange(10**18)),R.random()*10**R.randrange(-20,20)])
    if math.isfinite(x):
        for s in (repr(x),'%.25g'%x): add('flt',s,chk=lambda ok,r,w=x:None if ok and float(r)==w and len(re.sub(rb'^-|\.0$|\.|e.*','',r).strip(b'0'))<=len(re.sub(r'^-|\.0$|\.|e.*','',repr(w)).strip('0')) else 'want %r'%w) if False else add('flt',s,chk=lambda ok,r,w=x:None if ok and float(r)==w and len(re.sub(rb'^-|e.*|\.',b'',r).strip(b'0'))==len(re.sub(r'^-|e.*|\.','',repr(w)).strip('0')) else 'want %r'%w)
    # regex
    def rx(d=0):
        k=R.randrange(12 if d<3 else 5)
        if k<3: return R.choice('abc')
        if k==3: return R.choice(['.','[ab]','[^a]',r'\d',r'\w',r'\b'])
        if k==4: return R.choice(['a','b'])
        if k in(5,6): return rx(d+1)+rx(d+1)
        if k==7: return '(?:'+rx(d+1)+'|'+rx(d+1)+')'
        if k==8: return '('+rx(d+1)+')'
        return '(?:'+rx(d+1)+')'+R.choice(['*','+','?','{1,2}','*?','+?','??','{2}'])
    p=rx(); s=rs(10,'abc1 ')
    if R.random()<.2: p='^'+p
    if R.random()<.2: p+='$'
    try: ms=fa(p.replace('$',r'\Z'),s)
    except re.error: ms=None
    if ms is not None:
        w=''.join('%d,%d:'%m.span()+'\1'.join([m[0]]+[g or '' for g in m.groups()])+'\2' for m in ms)
        add('rx',p,s,chk=('regex',w))
tag=sys.argv[1]
open('in%s.txt'%tag,'w').write('\n'.join(' '.join([o,a.hex(),x.hex(),c.hex()]) for o,a,x,c,_ in C))
r=subprocess.run(['./h','in%s.txt'%tag],capture_output=True,text=True)
L=r.stdout.split('\n')[:-1]
print(len(C),len(L),r.returncode,r.stderr[:300])
from collections import Counter
cnt=Counter(); shown=Counter(); tot=Counter()
for (o,a,x,c,k),l in zip(C,L):
    ok=l[0]=='+'; v=bytes.fromhex(l[1:]); tot[o]+=1
    if isinstance(k,tuple): m=None if ok and v==b(k[1]) else 'want %r'%k[1]
    else: m=k(ok,v)
    if m:
        cnt[o]+=1
        if shown[o]<int(sys.argv[3] if len(sys.argv)>3 else 4): shown[o]+=1; print(o,repr(a)[:200],repr(x)[:60],'got',ok,repr(v)[:200],m[:200])
print(dict(tot)); print('differ',dict(cnt))
