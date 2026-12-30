"""deep_forms.py COMPILER [DEPTH]: one form in itself as deep as the parser allows (200): every way to run it must give an answer.
Prints for each form and command the smallest depth that fails with anything but the limit of the parser."""
import sys,os,subprocess,tempfile
C=sys.argv[1]; L=int(sys.argv[2]) if len(sys.argv)>2 else 199
n_=lambda a,m,z:(lambda n:a*n+m+z*n)
F={
'if':n_('if k < 9 { ','k += 1',' }'),
'if else':n_('if k > 9 { k += 1 } else { ','k += 1',' }'),
'else if':lambda n:'if k > 99 { k += 1 }'+' else if k > 9 { k += 1 }'*n,
'for':n_('for i in 0..1 { ','k += 1',' }'),
'while':n_('while k < 1 { ','k += 1',' }'),
'for data':n_('for i in 0..1 { a = [str(i)]; ','k += len(a[0])',' }'),
'match':n_('match k { 0 => { ','k += 1',' }\n _ => { k += 0 }\n }'),
'if let':n_('if let v = o { ','k += v',' }'),
'ternary':lambda n:'k = '+'k == 1 ? 1 : '*n+'2',
'paren':lambda n:'k = '+'('*n+'k'+')'*n,
'paren right':lambda n:'k = '+'(k%7+'*n+'k'+')'*n,
'calls':lambda n:'k = '+'f('*n+'k'+')'*n,
'min':lambda n:'k = '+'min(9, '*n+'k'+')'*n,
'len array':lambda n:'k = '+'len([str('*n+'k'+')])'*n,
'array':lambda n:'k = len('+'['*n+'k'+']'*n+')',
'map':lambda n:'k = len('+'{1: '*n+'k'+'}'*n+')',
'texts':lambda n:'k = len('+'str(1)+upper('*n+'"a"'+')'*n+')',
'lambda':lambda n:'k = '+'len(map([1], x => '*n+'k'+'))'*n,
'or else':lambda n:'k = '+'(o ?? '*n+'k'+')'*n,
'or else flat':lambda n:'k = '+'o ?? '*(n*4)+'k',
'and flat':lambda n:'if '+'k < 5 && '*(n*8)+'k < 6 { k += 1 }',
'and calls':lambda n:'if '+'f(k) < 9 && '*(n*8)+'k < 6 { k += 1 }',
'and texts':lambda n:'if '+'str(k) != "a" && '*(n*8)+'k < 6 { k += 1 }',
'question':lambda n:'if let v = g('+'g('*n+'1'+')?'*n+') { k += v }',
'spawn':lambda n:'k = '+'wait(spawn f('*n+'k'+'))'*n,
'struct':lambda n:'k = len('+'S { a: ['*n+'] }'*n+'.a)',
'let if let':lambda n:''.join(f'if let v{i} = o {{ let w{i} = v{i}+1; ' for i in range(n))+'k += v0'+' }'*n,
'return match':lambda n:'match k { 0 => { '*n+'k = 1'+' }\n _ => { }\n }'*n,
}
CMD=[('check',['check','F']),('run',['run','F']),('interpret',['run','--interpret','F']),('release',['build','--release','F','-o','O']),('fmt',['fmt','F']),('build -g',['build','-g','F','-o','O'])]
only=os.environ.get('CMDS','').split(',') if os.environ.get('CMDS') else None
def bad(form,cmd,n):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/p.fdg','w').write('fn f(x: int) -> int = x%5\n\nfn g(x: int) -> int! = x\n\nstruct S { a: [S] }\n\nfn go(o: int?) -> int! {\n\tvar k = 0\n\tvar a = [""]\n\t'+F[form](n)+'\n\treturn k+len(a)\n}\n\nfn main() {\n\tprint(go(1) ?? 0)\n}\n')
        try: r=subprocess.run([C]+[d+'/p.fdg' if x=='F' else d+'/o' if x=='O' else x for x in cmd],capture_output=True,text=True,errors='replace',timeout=60)
        except subprocess.TimeoutExpired: return 'slow'
        o=r.stdout+r.stderr
        if r.returncode<0 or 'overflow' in o: return 'CRASH '+o[:90]
        if r.returncode and 'nested too deeply' not in o and 'too long' not in o: return o[o.find('"code"'):][:230]
        return ''
for form in F:
    if len(sys.argv)>3 and form not in sys.argv[3:]: continue
    for name,cmd in CMD:
        if only and name not in only: continue
        n=L
        while bad(form,cmd,n)=='' and n>L-60 and False: n-=1
        # the deepest the parser takes: forms use one or more levels each
        first=None
        for n in (1,20,40,60,80,100,120,140,160,180,196,199):
            r=bad(form,cmd,n)
            if r: first=(n,r); break
        if first: print(f'{form} | {name} | from {first[0]}: {first[1]}'.replace('\n',' '),flush=True)
