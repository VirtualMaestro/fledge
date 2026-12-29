# text_model.py: writes in.txt and want.txt (what Python gives); `fledge run text_model.fdg` must print want.txt
import random,re,struct
r=random.Random(5); I=[];O=[]
def u16(b,big):
    b=b[:len(b)//2*2]; u=[x[0] for x in struct.iter_unpack('>H' if big else '<H',b)]; o='';i=0
    while i<len(u):
        c=u[i]; i+=1
        if 0xD800<=c<0xDC00 and i<len(u) and 0xDC00<=u[i]<0xE000: c=0x10000+((c-0xD800)<<10)+u[i]-0xDC00; i+=1
        elif 0xD800<=c<0xE000: c=0xFFFD
        o+=chr(c)
    return o.encode()
M=(1<<64)-1
def mix(x):
    x=(x+0x9e3779b97f4a7c15)&M; x=((x^x>>30)*0xbf58476d1ce4e5b9)&M; x=((x^x>>27)*0x94d049bb133111eb)&M; return x^x>>31
for _ in range(20000):
    k=r.choice('ublm')
    if k=='u':
        s=b''.join(r.choice([b'%',b'%4',b'%41',b'%fF',b'a',b'%%',b'+',b'g',b'%00',bytes([r.randrange(256)])]) for _ in range(r.randrange(1,9)))
        o=re.sub(rb'%([0-9a-fA-F]{2})',lambda m:bytes([int(m[1],16)]),s).hex()
    elif k=='m': s=bytes(r.randrange(256) for _ in range(8)); o=str(mix(int.from_bytes(s,'big')))
    else:
        s=b''.join(struct.pack('>H' if k=='b' else '<H',r.choice([r.randrange(65536),0xD800+r.randrange(1024),0xDC00+r.randrange(1024),65,0xFEFF])) for _ in range(r.randrange(1,7)))+r.choice([b'',b'x']); o=u16(s,k=='b').hex()
    I.append(k+' '+s.hex()); O.append(o)
open('in.txt','w').write('\n'.join(I)+'\n'); open('want.txt','w').write('\n'.join(O)+'\n')
