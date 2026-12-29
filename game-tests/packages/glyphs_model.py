"""glyphs_model.py FLEDGE PACKAGES FIRST COUNT [FONT..]: packages/glyphs against FreeType and HarfBuzz on the fonts of this machine: glyph of a
character, distances, box, outline, kerning, picture. Needs fonttools, freetype-py, uharfbuzz, numpy. With DAMAGE=1 the files are damaged
and it must only not stop. MODE=--interpret for that mode."""
import sys,os,random,subprocess,tempfile,shutil,glob,ctypes
import freetype as ft, uharfbuzz as hb, numpy as np
def fonts():
    all=sorted({os.path.realpath(p) for d in('/usr/share/fonts','/mnt/skills') for e in('ttf','otf','ttc') for p in glob.glob(f'{d}/**/*.{e}',recursive=True)}); return [p for p in all if ' ' not in p]
def outline(face,g):
    face.load_glyph(g,ft.FT_LOAD_NO_SCALE|ft.FT_LOAD_NO_BITMAP|ft.FT_LOAD_NO_HINTING); o=face.glyph.outline; out=[]
    o.decompose(None,lambda p,c:out.append(('M',p.x,p.y)),lambda p,c:out.append(('L',p.x,p.y)),lambda a,p,c:out.append(('Q',p.x,p.y,a.x,a.y)),lambda a,b,p,c:out.append(('C',p.x,p.y,a.x,a.y,b.x,b.y))); return out
def flat(steps,n=24):
    """closed lines"""
    C=[]
    for s in steps:
        k,x,y=s[:3]
        if k=='M': C.append([(x,y)]); continue
        px,py=C[-1][-1]
        if k=='L': C[-1].append((x,y))
        else:
            for i in range(1,n+1):
                t=i/n; u=1-t
                C[-1].append((u*u*px+2*u*t*s[3]+t*t*x,u*u*py+2*u*t*s[4]+t*t*y) if k=='Q' else (u**3*px+3*u*u*t*s[3]+3*u*t*t*s[5]+t**3*x,u**3*py+3*u*u*t*s[4]+3*u*t*t*s[6]+t**3*y))
    return C
def far(A,B):
    """how far the lines of A are from the lines of B"""
    if not A and not B: return 0
    if not A or not B: return 9e9
    seg=np.array([(*p,*q) for c in B for p,q in zip(c,c[1:]+c[:1])],float); P=np.array([p for c in A for p in c],float); a,b=seg[:,:2],seg[:,2:]; d=b-a; l=np.maximum((d*d).sum(1),1e-9); w=0
    for i in range(0,len(P),256):
        p=P[i:i+256,None]; t=np.clip(((p-a)*d).sum(2)/l,0,1)[...,None]; w=max(w,np.sqrt((((a+t*d)-p)**2).sum(2)).min(1).max())
    return w
def area(C): return sum(x*v-u*y for c in C for (x,y),(u,v) in zip(c,c[1:]+c[:1]))/2
def main():
    fl,pk,a,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); d=tempfile.mkdtemp(); here=os.path.dirname(os.path.abspath(__file__)); all=sys.argv[5:] or fonts(); harm=os.environ.get('DAMAGE')
    for f in('glyphs','cff','outline','raster'): shutil.copy(f'{pk}/glyphs/{f}.fdg',d)
    shutil.copy(here+'/glyphs_run.fdg',d); lines=[]; want=[]; bad={}
    T=lambda what,ok,where:ok or bad.setdefault(what,[]).append(where)
    for s in range(a,a+n):
        r=random.Random(s); path=all[s%len(all)]; name=os.path.basename(path)
        if harm:
            D=bytearray(open(path,'rb').read())
            if len(D)>3000000: continue
            num=min(D[5],60)
            for _ in range(r.choice((1,2,5,20,200))):
                i=r.randrange(len(D))
                if r.random()<.6 and num: k=12+16*r.randrange(num); o=int.from_bytes(D[k+8:k+12],'big'); i=min(len(D)-1,o+r.randrange(1+min(r.choice((8,40,400)),max(1,int.from_bytes(D[k+12:k+16],'big')))))
                elif r.random()<.2: i=r.randrange(min(len(D),300))
                D[i]=r.choice((0,255,128,127,1,r.randrange(256)))
            if r.random()<.1: D=D[:r.randrange(len(D))]
            path=f'{d}/{s}.ttf'; open(path,'wb').write(D); lines.append(f'font {path} 0'); want.append(('open',name,s)); lines.append('n'); want.append(None)
            for _ in range(25):
                g=r.choice((r.randrange(300),r.randrange(70000)))
                for q in(f'c {r.choice((r.randrange(32,1000),r.randrange(1<<17)))}',f'g {g}',f'k {r.randrange(300)} {g}',f'd {g} {r.choice((.01,.03,.1))}'): lines.append(q); want.append(None)
            continue
        try: face=ft.Face(path); H=hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        except Exception: continue
        if not face.is_scalable: continue
        try: face.select_charmap(ft.FT_ENCODING_UNICODE)
        except Exception: continue
        if face.has_multiple_masters if hasattr(face,'has_multiple_masters') else False: pass
        lines.append(f'font {path} 0'); want.append(('open',name,s)); lines.append('n'); want.append(('n',name,(face.units_per_EM,)))
        chars=[c for c,_ in face.get_chars()] or [32]; pick=[r.choice(chars) for _ in range(12)]+[c for c in(65,86,84,111,121,46,233,0x1ea5) if r.random()<.7]+[r.randrange(1<<17) for _ in range(6)]
        for c in pick: lines.append(f'c {c}'); want.append(('c',name,c,face.get_char_index(c)))
        G=[face.get_char_index(c) for c in pick]; G=[g for g in G if g]+[r.randrange(face.num_glyphs) for _ in range(4)]
        for g in G:
            try: o=outline(face,g)
            except Exception: continue
            m=face.glyph.metrics; lines.append(f'g {g}'); want.append(('g',name,g,m.horiAdvance,m.horiBearingX,o))
            px=r.choice((8,13,24,40,97)); face.set_pixel_sizes(px,px); up=face.units_per_EM; lines.append(f'd {g} {px/up!r}'); face.load_glyph(g,ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_NO_BITMAP|ft.FT_LOAD_RENDER); b=face.glyph.bitmap; want.append(('d',name,g,px,face.glyph.bitmap_left,-face.glyph.bitmap_top,b.width,b.rows,np.array(b.buffer,int).reshape(b.rows,b.pitch)[:,:b.width] if b.rows and b.width else None))
        for _ in range(8):
            u,v=r.choice(G),r.choice(G); B=hb.Buffer(); B.add_codepoints([u,v]) if False else None
            try: B.add_glyphs([u,v]) if hasattr(B,'add_glyphs') else None
            except Exception: pass
        L=[c for c in(65,86,84,111,121,87,89,97,46,44,76,80,70) if face.get_char_index(c)]
        for _ in range(8):
            if len(L)<2: break
            u,v=r.choice(L),r.choice(L); B=hb.Buffer(); B.add_str(chr(u)+chr(v)); B.guess_segment_properties(); hb.shape(H,B,{'kern':True,'liga':False,'calt':False,'ccmp':False,'clig':False,'locl':False,'rlig':False}); q=[p.x_advance for p in B.glyph_positions]; i=[p.codepoint for p in B.glyph_infos]; gu,gv=face.get_char_index(u),face.get_char_index(v)
            if i==[gu,gv]: lines.append(f'k {gu} {gv}'); want.append(('k',name,chr(u)+chr(v),q[0]-H.get_glyph_h_advance(gu)))
    open(d+'/c','w').write('\n'.join(lines)+'\n'); x=subprocess.run([fl,'run',*os.environ.get('MODE','').split(),d+'/glyphs_run.fdg',d+'/c'],capture_output=True,text=True,errors='replace'); O=x.stdout.split('\n')[:-1]
    if len(O)!=len(lines): 
        k=len(O)-('runtime_error' in x.stdout); j=min(k,len(lines)-1); w=next(want[i] for i in range(j,-1,-1) if want[i] and want[i][0]=='open'); print('STOPPED at seed',w[2],w[1],lines[j],x.stdout[-300:],x.stderr[-300:]); sys.exit(1)
    if harm: print(n,'damaged files,',sum(l=='open' for l in O),'opened, no stop'); shutil.rmtree(d); return
    count={}
    for l,w,t in zip(lines,want,O):
        k=w[0]; count[k]=count.get(k,0)+1
        if k=='open': T('refused',t=='open',(w[1],t)); shut=t!='open'; continue
        if shut: continue
        if k=='n': T('em',int(t.split()[0])==w[2][0],w[1])
        elif k=='c': T('glyph of a character',int(t)==w[3],w[1:]+(t,))
        elif k=='k': T('kern',int(t)==w[3],w[1:]+(t,))
        elif k=='g':
            head,box,steps=t.split('|'); adv,lsb=map(int,head.split()); T('advance',adv==w[3],w[1:4]+(adv,)); S=[(p[0],*map(int,p[1:])) for p in(q.split() for q in steps.split(',') if q)]; A,B=flat(w[5]),flat(S); e=max(far(A,B),far(B,A)); T('outline',e<=1.5,(w[1],w[2],round(float(e),1)))
            if A and e<=1.5: T('area',abs(area(A)-area(B))<=sum(len(c) for c in A)*60+abs(area(A))*.01,(w[1],w[2]))
            if A and B:
                X=[p[0] for c in B for p in c]; Y=[p[1] for c in B for p in c]; b=list(map(int,box.split())) if box!='none' else [0]*4; T('box',b[0]<=min(X)+1 and b[1]<=min(Y)+1 and b[2]>=max(X)-1 and b[3]>=max(Y)-1,(w[1],w[2],b,min(X),min(Y),max(X),max(Y)))
        else:
            q,p=t.split('|'); l,t2,W,Hh=map(int,q.split()); m=w[8]; big=np.zeros((400,600),int); two=big.copy()
            if m is not None and w[4]>-150 and w[5]>-200 and w[4]+w[6]<400 and w[5]+w[7]<150: big[w[5]+200:w[5]+200+w[7],w[4]+150:w[4]+150+w[6]]=m
            elif m is not None: continue
            if W: 
                if not(l>-150 and t2>-200 and l+W<400 and t2+Hh<150): T('picture far away',False,w[1:4]); continue
                two[t2+200:t2+200+Hh,l+150:l+150+W]=np.array(list(map(int,p.split()))).reshape(Hh,W)
            e=int(abs(big-two).max()); T('picture',e<=95,(w[1],w[2],w[3],e))
    for k,v in sorted(bad.items()): print(k,len(v),v[:int(os.environ.get('SHOW','4'))])
    print(n,'fonts,',count,sum(map(len,bad.values())),'wrong'); shutil.rmtree(d)
main()
