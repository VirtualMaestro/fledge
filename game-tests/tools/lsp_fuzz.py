# random edits and requests against `fledge lsp`
# lsp_fuzz.py COMPILER SEED N
import subprocess,json,random,sys,glob,os,re,select,time
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F,seed,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
files=[f for f in glob.glob(ROOT+'/tests/ok/*.fdg')+glob.glob(ROOT+'/examples/**/*.fdg',recursive=True)+glob.glob(ROOT+'/tests/shaders/*.fdg') if os.path.getsize(f)<9000]
TOK=re.compile(r'//[^\n]*|\$?@?"(?:\\.|[^"\\\n])*"|\w+|\s+|[^\w\s]+')
class L:
    def __init__(s): s.p=subprocess.Popen([F,'lsp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE); s.id=0; s.b=b''; s.rq('initialize',{'processId':None,'rootUri':None,'capabilities':{}}); s.nt('initialized',{})
    def send(s,m): d=json.dumps(m).encode(); s.p.stdin.write(b'Content-Length: %d\r\n\r\n'%len(d)+d); s.p.stdin.flush()
    def nt(s,m,p): s.send({'jsonrpc':'2.0','method':m,'params':p})
    def msg(s,t=20):
        end=time.time()+t
        while True:
            i=s.b.find(b'\r\n\r\n')
            if i>=0:
                k=int(re.search(rb'Content-Length: (\d+)',s.b[:i]).group(1))
                if len(s.b)>=i+4+k: m=json.loads(s.b[i+4:i+4+k]); s.b=s.b[i+4+k:]; return m
            r=select.select([s.p.stdout],[],[],max(0,end-time.time()))[0]
            if not r: raise TimeoutError
            d=os.read(s.p.stdout.fileno(),1<<16)
            if not d: raise EOFError(s.p.stderr.read()[-600:])
            s.b+=d
    def rq(s,m,p):
        s.id+=1; s.send({'jsonrpc':'2.0','id':s.id,'method':m,'params':p})
        while True:
            x=s.msg()
            if x.get('id')==s.id: return x
def u16(t): return len(t.encode('utf-16-le'))//2
r=random.Random(seed); l=L(); cnt={}
for k in range(n):
    f=r.choice(files); src=open(f).read(); uri='file://'+f; ver=1; hist=[]
    try:
        l.nt('textDocument/didOpen',{'textDocument':{'uri':uri,'languageId':'fledge','version':1,'text':src}})
        for step in range(6):
            t=TOK.findall(src); ids=[i for i,x in enumerate(t) if re.match(r'\w+$',x)]
            for _ in range(r.randint(1,3)):
                i=r.randrange(len(t)); c=r.random()
                if c<.3 and ids: t[r.choice(ids)]=t[r.choice(ids)]
                elif c<.5: t[i]=''
                elif c<.6: t[i]=t[i][:len(t[i])//2]
                elif c<.7: t.insert(i,r.choice(['é','😀','"','{','}','(','$"{','@"','//','\r\n','.','fn ','match ','\t','use x\n','`','\x00','<','=>']))
                elif c<.8: del t[i:i+r.randint(1,30)]
                else: t.insert(i,t[r.randrange(len(t))])
                if not t: t=['x']
                ids=[i for i,x in enumerate(t) if re.match(r'\w+$',x)]
            new=''.join(t); ver+=1; hist.append(new)
            l.nt('textDocument/didChange',{'textDocument':{'uri':uri,'version':ver},'contentChanges':[{'text':new}]}); src=new
            lines=src.split('\n')
            for _ in range(6):
                ln=r.randrange(len(lines)); col=r.randint(0,u16(lines[ln])+(1 if r.random()<.1 else 0)); pos={'line':ln,'character':col}
                if r.random()<.03: pos={'line':len(lines)+5,'character':99}
                m=r.choice(['hover','definition','completion','documentSymbol','formatting','codeAction']); q={'textDocument':{'uri':uri}}
                if m in('hover','definition','completion'): q['position']=pos
                if m=='formatting': q['options']={'tabSize':4,'insertSpaces':False}
                if m=='codeAction': q['range']={'start':pos,'end':pos}; q['context']={'diagnostics':[]}
                hist.append((m,pos)); a=l.rq('textDocument/'+m,q); cnt[m]=cnt.get(m,0)+(a.get('result') not in(None,[]))
                if 'error' in a: cnt['error']=cnt.get('error',0)+1; print('ERR',f,m,pos,a['error']) if cnt['error']<6 else 0
                # every place of an answer is inside its text
                def places(x):
                    if isinstance(x,dict):
                        if set(x)=={'start','end'}: yield x
                        for v in x.values(): yield from places(v)
                    elif isinstance(x,list):
                        for v in x: yield from places(v)
                if m in('hover','documentSymbol','formatting','codeAction'):
                    for p in places(a.get('result')):
                        for e in (p['start'],p['end']):
                            if e['line']>len(lines) or (e['line']<len(lines) and e['character']>u16(lines[e['line']].rstrip('\r'))+1): cnt['out']=cnt.get('out',0)+1; print('OUT',f,m,pos,p) if cnt['out']<6 else 0
        l.nt('textDocument/didClose',{'textDocument':{'uri':uri}})
    except (EOFError,TimeoutError,BrokenPipeError) as e:
        print('DEAD',type(e).__name__,f,str(e)[-400:]); json.dump(hist,open(f'dead{seed}_{k}.json','w')); l.p.kill(); l=L()
print(cnt)
