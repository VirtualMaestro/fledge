#!/usr/bin/env python3
"""hot_run.py FLEDGE FIRST COUNT: the programs of gen_rounds.py under `fledge run --hot`, as machine code and with
--interpret. The program writes its own next version and waits for it. A version that needs a restart is left out.
TAKE=1: also pop and remove, whose item a branch stores or gives up. FAST=1: machine code only.
J programs at a time (16): they mostly wait."""
import sys,os,re,subprocess,tempfile,shutil,collections,concurrent.futures as cf
import gen_rounds
def main_of(text): return text+'fn main() {\n'+''.join(f'	print($"{n} {{{n}()}}")\n' for n in re.findall(r'^fn (run\d+)\(',text,re.M))+'}\n'
HOT='''use time

var turn = 0
var place = 0

fn note(x: int) {
	print(x)
}

fn version() -> int {
	return %d
}

fn swap() {
	turn += 1
	if turn%%%d != 0 || place >= %d {
		return
	}
	let to = [%s][place]
	place += 1
	write_file("at", str(to))
	write_file("p.fdg", read_file($"v{to}.fdg"))
	var n = 0
	while version() != to && n < 5000 {
		time.sleep(2)
		n += 1
	}
	if n >= 5000 {
		print("no reload")
	}
}

'''
MODEL='''var turn = 0
var place = 0
var now = 0

fn note(x: int) {
	print(x)
}

fn ver() -> int {
	return now
}

fn swap() {
	turn += 1
	if turn%%%d != 0 || place >= %d {
		return
	}
	now = [%s][place]
	place += 1
}

'''
def one(seed):
    vs,model,every=gen_rounds.program(seed); every=max(every,2); out='same'; taken=0; left=0
    for mode in ([],) if os.environ.get('FAST') else ([],['--interpret']):
        order=list(range(1,len(vs))); d=tempfile.mkdtemp()
        try:
            while 1:
                seq=', '.join(map(str,order)) or '0'
                text=lambda n: main_of(vs[n].replace('struct Row',HOT%(n,every,len(order),seq)+'struct Row',1))
                for n in [0]+order: open(f'{d}/v{n}.fdg','w').write(text(n))
                shutil.copy(d+'/v0.fdg',d+'/p.fdg')
                try: x=subprocess.run([sys.argv[1],'run','--hot',*mode,'p.fdg'],cwd=d,capture_output=True,text=True,errors='replace',timeout=120)
                except subprocess.TimeoutExpired: return seed,'SLOW',taken,left
                if x.returncode in(75,76):
                    if x.returncode==76: return seed,'refused '+x.stdout[:200]+x.stderr[:200],taken,left
                    at=int(open(d+'/at').read()); order=order[:order.index(at)]+order[order.index(at)+1:]; left+=1; continue
                break
            taken+=x.stderr.count('"hot":"reloaded"')
            open(d+'/m.fdg','w').write(main_of(MODEL%(every,len(order),seq)+model([0]+order)))
            y=subprocess.run([sys.argv[1],'run','--interpret','m.fdg'],cwd=d,capture_output=True,text=True,errors='replace',timeout=120)
            stop='"runtime_error"' in y.stdout+y.stderr  # an overflow or a slice past the end: both must stop there
            if y.returncode and not stop: return seed,'MODEL '+y.stdout[-300:]+y.stderr[:300],taken,left
            if stop: x.stdout,y.stdout=(re.sub(r'"at":.*','',z.stdout) for z in(x,y))
            if x.returncode!=y.returncode: return seed,f'CRASH {x.returncode} {mode} {x.stderr[-200:]}',taken,left
            if x.stdout!=y.stdout: return seed,f'DIFFERENT {mode} order {order} '+x.stdout[-60:],taken,left
        finally: shutil.rmtree(d)
    return seed,out,taken,left
if __name__=='__main__':
    a,n=int(sys.argv[2]),int(sys.argv[3]); tot=collections.Counter(); T=L=0
    with cf.ThreadPoolExecutor(int(os.environ.get('J','16'))) as p:
        for s,res,t,l in p.map(one,range(a,a+n)):
            tot[res.split()[0]]+=1; T+=t; L+=l
            if res!='same': print(s,res,flush=True)
    print(dict(tot),'reloads: taken',T,'left out',L); sys.exit(any(k!='same' for k in tot))
