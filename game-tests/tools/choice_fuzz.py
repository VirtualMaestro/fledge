#!/usr/bin/env python3
"""choice_fuzz.py NEW OLD FROM TO: random `c ? a : b` with `f(x)?` in all parts and any blanks; NEW must not refuse or change what OLD takes."""
import random,subprocess,sys,json,tempfile,os
from concurrent.futures import ThreadPoolExecutor
NEW,OLD=sys.argv[1:3]; A,B=map(int,sys.argv[3:5])
def expr(r,d):
    k=r.random()
    if d<=0 or k<.3: return r.choice(['n','k','3','num(n)?','nums(n)?[1]','num(k)?-1','num(k)? - 1','nums(k)?[0]','(n)','[7,8][0]','-1','num(-1+n)?'])
    if k<.75:
        c=r.choice(['n>1','nums(n)?[0]==3','k<n','num(n)?-1==k','n==k','(b(n)?)','nums(n)?[2]<k'])
        q,co=r.choice(['?',' ? ','? ',' ?']),r.choice([':',' : ',': ',' :'])
        return f'{c}{q}{expr(r,d-1)}{co}{expr(r,d-1)}'
    return f'{expr(r,0)}{r.choice("+-*")}({expr(r,d-1)})'
TOP='''fn num(n: int) -> int! {
	if n<0 { fail("x") }
	return n
}
fn b(n: int) -> bool! {
	if n<0 { fail("x") }
	return n>2
}
fn nums(n: int) -> [int]! {
	if n<0 { fail("x") }
	return [n, n+1, n+2]
}
'''
def run(c,p):
    q=subprocess.run([c,'run',p],capture_output=True,text=True,timeout=60); return q.stdout if q.returncode==0 else 'REFUSED '+q.stdout[:300]
def one(s):
    r=random.Random(s); e=expr(r,3)
    with tempfile.TemporaryDirectory() as d:
        p=d+'/x.fdg'; open(p,'w').write(TOP+f'fn g(n, k: int) -> int! {{\n\tlet x = {e}\n\treturn x\n}}\nfn main() {{\n\tfor n in 0..5 {{ for k in 0..5 {{ print(g(n, k) ?? -99) }} }}\n}}\n')
        a,o=run(NEW,p),run(OLD,p); return e,a,o
n={}
with ThreadPoolExecutor(4) as x:
    for e,a,o in x.map(one,range(A,B)):
        k='same' if a==o else 'WORSE' if a[:7]=='REFUSED' and o[:7]!='REFUSED' else 'better' if o[:7]=='REFUSED' and a[:7]!='REFUSED' else 'both refuse' if a[:7]=='REFUSED' else 'DIFFERENT'
        if k=='same' and a[:7]=='REFUSED': k='both refuse'
        n[k]=n.get(k,0)+1
        if k in('WORSE','DIFFERENT') and n[k]<8: print(k,e,a[:200])
print(n)
