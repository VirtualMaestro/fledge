"""width_fuzz.py DIR FROM TO: programs of int, long and small integer expressions with checked and unchecked, for with_vector.py
(and to compare the modes): each value is told by a test that fails,
so that one which stops with an overflow does not hide the others: MODE=test."""
import sys,random,os
def gen(seed):
    r=random.Random(seed); N='a b c'.split(); L='p q'.split(); S='m.u8v m.i16v'.split()
    def i(d):
        if d<=0 or r.random()<.15: return r.choice(N+S+[str(r.choice([1,2,3,7,31,1000,65536,100000]))])
        k=r.randrange(14)
        if k<4: return f'({i(d-1)}{r.choice("+-*")}{i(d-1)})'
        if k<8: return f'unchecked({i(d-1)}{r.choice("+-*")}{i(d-1)})'
        if k==8: return f'checked({r.choice(N)}%1000{r.choice("+-*")}{r.choice(N)}%1000)'
        if k==9: return f'{r.choice(["min","max"])}({i(d-1)}, {i(d-1)})'
        if k==10: return f'unchecked(-{r.choice(N)})'
        if k==11: return f'({i(d-1)}{r.choice(["&","|","^"])}{i(d-1)})'
        if k==12: return f'({i(d-1)}%{r.choice([7,1000,65537])})'
        return f'unchecked({r.choice(["min","max"])}({i(d-1)}*{r.choice(N)}, {i(d-1)}))'
    def l(d):
        if d<=0: return r.choice(L)
        k=r.randrange(9)
        if k<2: return f'long({i(d)})'
        if k<5: return f'({l(d-1)}{r.choice("+-")}{i(d)})'
        if k==5: return f'({i(d)}+{l(d-1)})'
        if k==6: return f'{r.choice(["min","max"])}({l(d-1)}, {i(d)})'
        if k==7: return f'({l(d-1)}%1000003*{i(d)})'
        return f'(a > b ? {l(d-1)} : {i(d)})'
    o=[]
    for n in range(12):
        k=r.randrange(9); d=r.randint(1,3)
        if k<3: b=f'return str({l(d)})'
        elif k==3: b=f'let x: long = {i(d)}\n\treturn str(x)'
        elif k==4: b=f'return str(contains(xs, {i(d)}))+str(find(xs, {i(d)}))'
        elif k==5: b=f'return str({l(d)} {r.choice(["<","==",">="])} {i(d)})'
        elif k==6: b=f'var x: long = {l(0)}\n\tx {r.choice("+-")}= {i(d)}\n\treturn str(x)'
        elif k==7: b=f'let ls: [long] = [{i(d)}, {l(1)}]\n\treturn str(ls[0])+" "+str(ls[1])'
        else: b=f'return str(f64({i(d)}))+take({i(d)})'
        o.append(f'fn f{n}(a, b, c: int, p, q: long, m: Sm, xs: [int]) -> str {{\n\t{b}\n}}\n')
    vs=[(5,-3,17),(1000,77777,-2),(65536,65535,46341),(2147483,-1001,9)]
    m='struct Sm { u8v: u8, i16v: i16 }\n\nfn take(x: long) -> str = str(x)\n\nfn main() {}\n'
    for v,(a,b,c) in enumerate(vs):
        w=f'{a}, {b}, {c}, {r.randint(-9**9,9**9)}, {r.randint(0,10**12)}, Sm {{ u8v: {r.randint(0,255)}, i16v: {r.randint(-9999,9999)} }}, [0, 1, 25, -65536, 705032704]'
        for n in range(12): m+=f'\ntest "{n} {v}" {{ assert f{n}({w}) == "?" }}\n'
    return '\n'.join(o)+'\n'+m
if __name__=='__main__':
    for s in range(int(sys.argv[2]),int(sys.argv[3])): open(f'{sys.argv[1]}/w{s}.fdg','w').write(gen(s))
