import socket,sys,time,threading
P=int(sys.argv[1])
def send(parts,want):
    s=socket.create_connection(('127.0.0.1',P)); got=[b'']; t=time.time(); done=threading.Event(); cnt=[0]
    def rd():
        tail=b''
        while True:
            b=s.recv(1<<20)
            if not b: break
            x=tail+b; cnt[0]+=x.count(b'HTTP/1.1 '); tail=x[-8:]
            if cnt[0]>=want: break
        done.set()
    threading.Thread(target=rd,daemon=True).start()
    try:
        for p in parts: s.sendall(p)
    except OSError as e: print('send',e)
    done.wait(100); return round(time.time()-t,3),cnt[0]
G=b'GET / HTTP/1.1\r\nHost: a\r\n\r\n'
for n in (20000,80000,320000): print('pipelined get',n,send([G*n],n),flush=True)
for n in (20000,80000,320000): print('pipelined post',n,send([(b'POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 1\r\n\r\nx')*n],n),flush=True)
H=b'POST / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n'
for n in (100000,400000,1600000,6400000): print('chunks of 1',n,send([H,b'1\r\nx\r\n'*n,b'0\r\n\r\n'],1),flush=True)
for n in (100000,400000,1600000): print('chunk ext',n,send([H,b'1;a=b\r\nx\r\n'*n,b'0\r\n\r\n'],1),flush=True)
for n in (1000000,4000000,16000000,60000000): print('length',n,send([b'POST / HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n'%n,b'x'*n],1),flush=True)
for n in (2000,8000,32000): print('small pieces',n,send([b'POST / HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n'%n]+[b'x']*n,1),flush=True)
