import subprocess,sys,time,threading
F=sys.argv[1]; mode=sys.argv[2:]
BASE='''use time

struct S { n: int, log: [str] }

fn step(s: S) -> str = "a"+str(s.n)

fn main() {
	let s = S { n: 0, log: [] }
	while s.n<100 {
		s.n += 1
		print(step(s))
		time.sleep(20)
	}
}
'''
def run(name,edits,want):
    open('m.fdg','w').write(BASE); p=subprocess.Popen([F,'run',*mode,'--hot','m.fdg'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    out=[];err=[]
    a=threading.Thread(target=lambda:[out.append(l.strip()) for l in p.stdout]); b=threading.Thread(target=lambda:[err.append(l.strip()) for l in p.stderr]); a.start(); b.start()
    time.sleep(.5); t=BASE
    for x,y in edits:
        assert x in t,x
        t=t.replace(x,y); open('m.fdg','w').write(t); time.sleep(.6)
    code=p.wait(20)
    a.join(); b.join()
    print(name,'| want',want,'| exit',code,'| out',out[:1],out[-1:],len(out),'| lines',[l[:170] for l in err])
run('body',[('"a"+','"b"+')],'reloaded, b, n goes on')
run('error then right',[('"a"+','1+'),('1+','"c"+')],'rejected, reloaded, c')
run('new function and constant',[('fn step(s: S) -> str = "a"+str(s.n)','const K = "k"\nfn more(n: int) -> str = K+str(n)\nfn step(s: S) -> str = more(s.n)')],'added more')
run('main changed',[('print(step(s))','print("X"+step(s))')],'reloaded, old loop')
run('struct field',[('log: [str] }\n\nfn','log: [str], z: int }\n\nfn'),],'an error in main: rejected')
run('struct field right',[('n: int, log','n: long, log')],'restart or rejected')
run('result type',[('fn step(s: S) -> str = "a"+str(s.n)','fn step(s: S) -> int = s.n')],'restart 75')
run('starts to store',[('fn step(s: S) -> str = "a"+str(s.n)','fn step(s: S) -> str {\n\tpush(s.log, "x"+str(s.n))\n\treturn "s"+str(len(s.log))\n}')],'restart 75')
