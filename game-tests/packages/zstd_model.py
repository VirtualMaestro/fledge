#!/usr/bin/env python3
"""zstd_model.py FLEDGE PACKAGES FIRST COUNT (needs pip zstandard): packages/zstd against the C library. What C packs with
random settings must come out the same; what Fledge packs must be read by C; damaged data must give an error or what C gives."""
import random,sys,os,subprocess,tempfile,shutil,collections,zstandard as Z
here=os.path.dirname(os.path.abspath(__file__))
WORDS=[bytes(random.Random(i).choice(b'abcdefghijklmnopqrstuvwxyz') for _ in range(random.Random(i).randrange(2,9))) for i in range(300)]
def data(r):
    n=r.choice([0,1,2,3,7,8,20,100,255,256,257,1000,1023,5000,65535,65536,70000,131071,131072,131073,200000,300000]); k=r.randrange(9)
    if k==0: return r.randbytes(n)
    if k==1: return bytes([r.randrange(256)])*n
    if k==2: a=r.randbytes(r.randrange(1,40)); return (a*(n//len(a)+1))[:n]
    if k==3: return b' '.join(r.choice(WORDS) for _ in range(n//5))[:n]
    if k==4: s=bytes(r.sample(range(256),r.choice([2,3,17,64]))); return bytes(r.choices(s,k=n))
    if k==5: s=list(range(256)); w=[1/(i+1)**r.choice([1,2,3]) for i in s]; return bytes(r.choices(s,w,k=n))
    if k==6: # far repeats
        a=r.randbytes(min(n,3000)); return (a+b''.join(r.choice([a[r.randrange(len(a) or 1):][:r.randrange(3,400)],r.randbytes(3)]) for _ in range(max(0,n-3000)//100)))[:n] if a else b''
    if k==7: return b''.join(i.to_bytes(4,'little') for i in range(n//4))
    return b''.join(data(random.Random(r.random())) for _ in range(3))[:600000]
def pack(r,b):
    kw=dict(write_checksum=r.random()<.5,write_content_size=r.random()<.7)
    if r.random()<.5: p=Z.ZstdCompressionParameters.from_level(r.choice([-5,1,2,3,4,5,7,9,12,15,17,19]),window_log=r.choice([10,11,14,17,19,20,22]),strategy=r.randrange(1,10),enable_ldm=r.random()<.2,min_match=r.choice([3,4,5,6,7]),target_length=r.choice([0,1,8,100,999]),**kw); c=Z.ZstdCompressor(compression_params=p)
    else: c=Z.ZstdCompressor(level=r.choice([-7,-1,1,2,3,5,6,8,10,13,16,18,19]),**kw)
    if r.random()<.5: return c.compress(b)
    o=c.compressobj(); s=b''; i=0
    while i<len(b):
        n=r.choice([1,10,1000,50000,200000]) if len(b)<3000 else r.choice([5000,50000,200000]); s+=o.compress(b[i:i+n]); i+=n
        if r.random()<.4: s+=o.flush(Z.COMPRESSOBJ_FLUSH_BLOCK)
    return s+o.flush()
def c_read(b):
    out=b''
    try:
        while b:
            if b[:4]>=b'\x50' and b[1:4]==b'\x2a\x4d\x18' and 0x50<=b[0]<=0x5f:
                n=int.from_bytes(b[4:8],'little'); 
                if len(b)<8+n: return None
                b=b[8+n:]; continue
            d=Z.ZstdDecompressor(max_window_size=2**31).decompressobj(); out+=d.decompress(b)
            if not d.eof: return None
            b=d.unused_data
    except Z.ZstdError: return None
    return out
def main(fl,pk,a,n):
    d=tempfile.mkdtemp(); C=[]; bad=0; cnt=collections.Counter()
    for f in os.listdir(pk+'/zstd'):
        if f.endswith('.fdg'): shutil.copy(pk+'/zstd/'+f,d)
    shutil.copy(here+'/zstd_run.fdg',d)
    for s in range(a,a+n):
        r=random.Random(s); b=data(r); f=f'{d}/{s}'; k=r.randrange(4)
        if k==0: open(f,'wb').write(b); C.append((s,'e',b,r.randrange(1,10))); continue
        z=pack(r,b); w=b; lim=0; kind='d'
        if r.random()<.15: b2=data(r); z+=pack(r,b2); w+=b2
        if r.random()<.1: x=r.randbytes(r.randrange(20)); x=bytes([0x50+r.randrange(16),0x2a,0x4d,0x18])+len(x).to_bytes(4,'little')+x; z=x+z if r.random()<.5 else z+x
        if k==1: # damage
            z=bytearray(z); kind='x'
            for _ in range(r.choice([1,1,2,5])):
                if not z: break
                i=r.randrange(len(z)) if r.random()<.5 else r.randrange(min(len(z),40)); t=r.randrange(4)
                if t==0: z[i]^=1<<r.randrange(8)
                elif t==1: z[i]=r.randrange(256)
                elif t==2: del z[i:i+r.choice([1,2,10**6])]
                else: z[i:i]=r.randbytes(r.choice([1,3]))
            z=bytes(z); w=c_read(z); lim=50_000_000
        elif r.random()<.1 and w: lim=r.choice([len(w)-1,len(w),len(w)//2+1])
        open(f,'wb').write(z); C.append((s,kind,w,lim))
    open(d+'/c','w').write(''.join(f'{"e" if k=="e" else "d"} {d}/{s} {x}\n' for s,k,w,x in C))
    x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/zstd_run.fdg',d+'/c'],capture_output=True,text=True); L=x.stdout.splitlines()
    if x.returncode: print('STOPPED in case',C[min(len(L),len(C)-1)][0],x.stderr[:400],L[-1:]); bad+=1
    for (s,k,w,lim),l in zip(C,L):
        o=open(f'{d}/{s}.out','rb').read() if l=='ok' else None; m=None
        if k=='e': m=None if c_read(o)==w else 'C cannot read it'; cnt['packed']+=1
        elif k=='x':
            cnt['damaged '+('C ok ' if w is not None else 'C err ')+('F ok' if o is not None else 'F err')]+=1
            if o is not None and w is not None and o!=w: m='OTHER RESULT'
            elif o is not None and w is None: m='taken, C refuses'
            elif o is None and w is not None and len(w)<=lim: m='refused, C takes: '+l
        elif lim and len(w)>lim: m='over the limit' if o is not None else None
        else: cnt['read']+=1; m=None if o==w else 'WRONG '+l
        if m: bad+=1; print(s,m,len(w) if w is not None else '')
    shutil.rmtree(d); print(dict(cnt),bad,'bad'); return bad
if __name__=='__main__': sys.exit(main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))>0)
