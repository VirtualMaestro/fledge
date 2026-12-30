"""tall_time.py COMPILER [LIMIT]: expressions as tall as the parser allows (LIMIT, 3000): every command must give an answer, not a crash.
Prints for each form and command the smallest height that crashes."""
import sys,os,subprocess,tempfile
C=sys.argv[1]; L=int(sys.argv[2]) if len(sys.argv)>2 else 3000
F={
'sum':lambda n:('let x = len(args())','+'.join(['x']*n)),
'long sum':lambda n:('let x = long(len(args()))','+'.join(['x']*n)),
'checked mul':lambda n:('let x: long = 1','*'.join(['x']*n)),
'float sum':lambda n:('let x = 0.5','+'.join(['x']*n)),
'text sum':lambda n:('let x = "a"','len('+'+'.join(['x']*n)+')'),
'text ints':lambda n:('let x = 1','len('+'+'.join(['str(x)']*n)+')'),
'and':lambda n:('let x = len(args()) == 0','&&'.join(['x']*n)),
'and compare':lambda n:('let x = len(args())','&&'.join(['x==0']*(n-1))),
'or':lambda n:('let x = len(args()) == 5','||'.join(['x']*n)),
'bits':lambda n:('let x = 1','|'.join(['x']*n)),
'mixed':lambda n:('let x = 1','+'.join(['x*x%7']*(n-3))),
'calls':lambda n:('let x = 1','+'.join(['f(x)']*(n-3))),
'index':lambda n:('let x = [1]','+'.join(['x[0]']*(n-3))),
'vectors':lambda n:('let x = vec3(1.0, 2.0, 3.0)','f64(('+'+'.join(['x']*(n-4))+').x)'),
'template':lambda n:('let x = "a"','len($"'+'{x}'*(n-3)+'")'),
'arrays':lambda n:('let x = [1]','len('+'+'.join(['x']*(n-3))+')'),
'fields':lambda n:('let s = S { a: none, k: 1 }\nif let t = s.a { print(t.k) }\nlet x = s','x'+'.b()'*0+'.k'),
'field chain':lambda n:('let x = loop_s()','x'+'.l'*(n-3)+'.k'),
'or else':lambda n:('let x: int? = none','??'.join(['x']*(n-3))+'??1'),
'or else long':lambda n:('let x: int? = none','??'.join(['x']*(n*20))+'??1'),
'ternary':lambda n:('let x = len(args())','x==0 ? 1 : '*(n-3)+'2'),
'ternary long':lambda n:('let x = len(args())','x==0 ? 1 : '*(n*20)+'2'),
'question':lambda n:('let x: int? = 1','x'+'?'*(n-3)),
'index chain':lambda n:('let x = [[1]]','x'+'[0]'*(n-3)),
'minus':lambda n:('let x = 1','- '*(n-3)+'x'),
'lines':lambda n:('let x = 1','('+'+\n'.join(['x']*(n-3))+')'),
'operators':lambda n:('let x = P { a: 1 }','('+'+'.join(['x']*(n-4))+').a'),
}
CMD=[('check',['check','F']),('run',['run','F']),('interpret',['run','--interpret','F']),('hot',['run','--hot','F']),('build',['build','F','-o','O']),('build -g',['build','-g','F','-o','O']),('release',['build','--release','F','-o','O']),('fmt',['fmt','F']),('test',['test','F']),('lint',['lint','F']),('outline',['outline','F'])]
only=os.environ.get('CMDS','').split(',') if os.environ.get('CMDS') else None
def crash(form,cmd,n):
    pre,e=F[form](n)
    with tempfile.TemporaryDirectory() as d:
        open(d+'/p.fdg','w').write('fn f(x: int) -> int = x%5\n\nstruct S { a: S?, k: int }\n\nvalue struct P { a: int }\n\nfn +(a, b: P) -> P = P { a: (a.a+b.a)%1000 }\n\nstruct L { l: L, k: int }\n\nfn loop_s() -> L = loop_s()\n\nfn main() {\n\t'+pre+'\n\tprint('+e+')\n}\n')
        try: r=subprocess.run([C]+[d+'/p.fdg' if x=='F' else d+'/o' if x=='O' else x for x in cmd],capture_output=True,text=True,errors='replace',timeout=120)
        except subprocess.TimeoutExpired: return 'slow'
        if r.returncode<0 or 'overflow' in r.stderr: return 'crash'
        return (r.stdout+r.stderr)[:160] if r.returncode else ''
if __name__=='__main__':
    for form in F:
        if os.environ.get('FORMS') and form not in os.environ['FORMS'].split(','): continue
        for name,cmd in CMD:
            if only and name not in only: continue
            top=crash(form,cmd,L)
            if not top or top!='crash':
                if top and 'too long' not in top: print(f'{form} | {name} | {top}',flush=True)
                continue
            lo,hi=100,L
            while hi-lo>60:
                m=(lo+hi)//2
                if crash(form,cmd,m)=='crash': hi=m
                else: lo=m
            print(f'{form} | {name} | crashes at {hi}',flush=True)
